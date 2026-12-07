import unittest
from importlib.metadata import distribution
from unittest.mock import Mock, patch

from cscience.features.api import TextBatch

try:
    from cscience.features.text2sdg import (
        SdgHitData,
        Text2SdgConnector,
        Text2SdgConversionProvider,
        Text2SdgFeature,
    )
except ModuleNotFoundError as error:
    if error.name != "cscience.features.text2sdg":
        raise
    raise unittest.SkipTest(
        "The optional Text2SDG feature is not installed."
    ) from error


class TestSdgHits(unittest.TestCase):
    def test_detect_returns_typed_hits_and_preserves_batch_keys(self) -> None:
        rows = self.enterContext(
            patch.object(
                Text2SdgFeature,
                "_detect_rows",
                return_value=[("2", "SDG-13", "Ensemble equal", 1)],
            )
        )
        connector = Text2SdgConnector()

        self.assertEqual(connector.detect([]), [])
        rows.assert_not_called()

        self.assertEqual(
            connector.detect(["Databases", "Climate change"]),
            [SdgHitData(1, "SDG-13", "Ensemble equal", 1)],
        )
        rows.assert_called_once_with(("Databases", "Climate change"))

        sparse = connector.feature.detect(
            TextBatch({42: "Climate change", 7: "Databases"})
        )
        self.assertEqual(
            sparse.data(), (SdgHitData(42, "SDG-13", "Ensemble equal", 1),)
        )

        rows.return_value = []
        self.assertEqual(connector.detect(["Databases"]), [])

    def test_discovery_and_metadata(self) -> None:
        entries = distribution("cscience-feature-text2sdg").entry_points.select(
            group="cscience.features", name="text2sdg"
        )
        (entry,) = entries
        registry = Mock()
        entry.load()(registry)
        registry.register.assert_called_once_with(
            "text2sdg", Text2SdgConversionProvider
        )

        connector = Text2SdgConnector()
        service = connector.get_service_info()
        self.assertEqual(service.identifier, "text2sdg")
        self.assertEqual(connector.get_feature_info().namespace, service.identifier)
        self.assertEqual(set(service.operations), {"detect"})
        self.assertEqual(service.operations["detect"].return_type, "list[SdgHitData]")

    def test_r_factor_label_is_read_instead_of_factor_code(self) -> None:
        robjects = self._require_robjects()
        detector = robjects.r(
            """
            function(text, verbose) {
                stopifnot(length(text) == 2, !verbose)
                data.frame(document = factor("2", levels = c("2", "1")),
                           sdg = "SDG-13", system = "Ensemble equal", hit = 1L)
            }
            """
        )
        connector = Text2SdgConnector()
        with patch.object(Text2SdgFeature, "_detect_sdg", property(lambda _: detector)):
            self.assertEqual(
                connector.detect(["Databases", "Climate change"]),
                [SdgHitData(1, "SDG-13", "Ensemble equal", 1)],
            )

    def test_detect_with_text2sdg(self) -> None:
        self._require_robjects()
        from rpy2.robjects.packages import isinstalled

        if not isinstalled("text2sdg"):
            self.skipTest("The text2sdg R package is required for this test.")

        texts = [
            "This course introduces relational database systems.",
            "Climate change mitigation requires expanding renewable energy. "
            "We investigate how solar photovoltaics and wind power can reduce "
            "greenhouse gas emissions and prevent global warming. Our study evaluates "
            "climate policy, decarbonization pathways and emissions targets under the "
            "Paris Agreement.",
            "This project aims to reduce child mortality and improve maternal health by "
            "providing vaccines and improving access to healthcare. We develop a "
            "tuberculosis vaccine to prevent infectious diseases in rural communities "
            "and evaluate immunization and clinical outcomes.",
        ]
        hits = Text2SdgConnector().detect(texts)
        detected = {(hit.document, hit.sdg) for hit in hits}

        self.assertIn((1, "SDG-13"), detected)
        self.assertIn((2, "SDG-03"), detected)

    def _require_robjects(self):
        try:
            from rpy2.situation import get_r_home

            if get_r_home() is None:
                self.skipTest("R is required for this test.")

            import rpy2.robjects as robjects
        except ModuleNotFoundError as error:
            if error.name not in {"rpy2", "rpy2.situation", "rpy2.robjects"}:
                raise
            self.skipTest("rpy2 is required for this test.")
        return robjects
