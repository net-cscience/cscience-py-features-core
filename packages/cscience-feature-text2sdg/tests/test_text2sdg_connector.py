from importlib.metadata import distribution
from unittest.mock import Mock

import pytest

from cscience.features.api import TextBatch

pytest.importorskip("cscience.features.text2sdg", exc_type=ModuleNotFoundError)

from cscience.features.text2sdg import (  # noqa: E402
    SdgHitData,
    Text2SdgConnector,
    Text2SdgConversionProvider,
    Text2SdgFeature,
)


def test_detect_returns_typed_hits_and_preserves_batch_keys(monkeypatch):
    rows = Mock(return_value=[("2", "SDG-13", "Ensemble equal", 1)])
    monkeypatch.setattr(Text2SdgFeature, "_detect_rows", rows)
    connector = Text2SdgConnector()

    assert connector.detect([]) == []
    rows.assert_not_called()

    assert connector.detect(["Databases", "Climate change"]) == [
        SdgHitData(1, "SDG-13", "Ensemble equal", 1),
    ]
    rows.assert_called_once_with(("Databases", "Climate change"))

    sparse = connector.feature.detect(TextBatch({42: "Climate change", 7: "Databases"}))
    assert sparse.data() == (SdgHitData(42, "SDG-13", "Ensemble equal", 1),)

    rows.return_value = []
    assert connector.detect(["Databases"]) == []


def test_discovery_and_metadata():
    entries = distribution("cscience-feature-text2sdg").entry_points.select(
        group="cscience.features", name="text2sdg"
    )
    (entry,) = entries
    registry = Mock()
    entry.load()(registry)
    registry.register.assert_called_once_with("text2sdg", Text2SdgConversionProvider)

    connector = Text2SdgConnector()
    service = connector.get_service_info()
    assert service.identifier == connector.get_feature_info().namespace == "text2sdg"
    assert set(service.operations) == {"detect"}
    assert service.operations["detect"].return_type == "list[SdgHitData]"


@pytest.fixture
def robjects():
    situation = pytest.importorskip("rpy2.situation")
    if situation.get_r_home() is None:
        pytest.skip("R is required for this test.")
    return pytest.importorskip("rpy2.robjects")


def test_r_factor_label_is_read_instead_of_factor_code(robjects, monkeypatch):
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
    monkeypatch.setattr(Text2SdgFeature, "_detect_sdg", property(lambda _: detector))
    assert connector.detect(["Databases", "Climate change"]) == [
        SdgHitData(1, "SDG-13", "Ensemble equal", 1),
    ]


def test_detect_with_text2sdg(robjects):
    from rpy2.robjects.packages import isinstalled

    if not isinstalled("text2sdg"):
        pytest.skip("The text2sdg R package is required for this test.")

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

    assert (1, "SDG-13") in detected
    assert (2, "SDG-03") in detected
