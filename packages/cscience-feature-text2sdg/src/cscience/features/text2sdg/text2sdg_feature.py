from collections.abc import Callable
from functools import cached_property
from typing import Any

from cscience.features.api import FeatureBase, FeatureInfo, TextBatch

from .text2sdg_config import Text2SdgConfig
from .text2sdg_datatypes.sdg_hits import SdgHitData, SdgHits


class Text2SdgFeature(FeatureBase["Text2SdgFeature", Text2SdgConfig]):
    """Detect UN Sustainable Development Goals in a batch of documents."""

    def _initialize(self, config: Text2SdgConfig) -> None:
        """Defer loading R until the first detection call."""

    @cached_property
    def _detect_sdg(self) -> Callable[..., Any]:
        from rpy2.robjects.packages import PackageNotInstalledError, importr

        try:
            return importr("text2sdg").detect_sdg
        except PackageNotInstalledError as error:
            raise RuntimeError(
                'Install the R package with install.packages("text2sdg").'
            ) from error

    def _detect_rows(self, texts: tuple[str, ...]) -> list[tuple[str, str, str, int]]:
        try:
            from rpy2 import robjects
            from rpy2.rinterface_lib.openrlib import rlock
        except (ImportError, OSError, ValueError) as error:
            raise RuntimeError(
                "Text2SDG requires a working R installation and rpy2."
            ) from error

        with rlock, robjects.default_converter.context():
            table = self._detect_sdg(robjects.StrVector(texts), verbose=False)
            # R factor codes can differ from their document labels.
            documents = robjects.baseenv["as.character"](table.rx2("document"))
            return list(
                zip(
                    documents,
                    table.rx2("sdg"),
                    table.rx2("system"),
                    table.rx2("hit"),
                    strict=True,
                )
            )

    def detect(self, texts: TextBatch) -> SdgHits:
        """Detect SDG hits and map document positions to the input batch keys."""
        document_keys = dict(enumerate(texts.ordered_keys(), start=1))
        rows = self._detect_rows(texts.ordered_values())
        return SdgHits(
            tuple(
                SdgHitData(
                    document=document_keys[int(document)],
                    sdg=sdg,
                    system=system,
                    hit=int(hit),
                )
                for document, sdg, system, hit in rows
            )
        )

    def get_feature_info(self) -> FeatureInfo:
        return FeatureInfo(
            namespace=self.config.namespace,
            feature_type=type(self).__name__,
            model_name="text2sdg",
            device="cpu",
            configuration=self.config.model_dump(mode="json"),
        )
