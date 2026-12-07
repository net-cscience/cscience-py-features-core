from cscience.features.api import (
    ConnectorBase,
    FeatureInfo,
    FunctionConnector,
    ServiceInfo,
    TextBatch,
)

from .text2sdg_config import Text2SdgConfig
from .text2sdg_conversion_provider import Text2SdgConversionProvider
from .text2sdg_datatypes.sdg_hits import SdgHitData, SdgHits
from .text2sdg_feature import Text2SdgFeature


class Text2SdgConnector(ConnectorBase):
    """Public connector for detecting SDGs in text."""

    def __init__(self, config: Text2SdgConfig | None = None) -> None:
        if config is None:
            config = Text2SdgConfig.load_defaults()
        self.feature = Text2SdgFeature.get_instance(config)
        super().__init__(Text2SdgConversionProvider(self.feature))

    def detect(self, texts: list[str]) -> list[SdgHitData]:
        """Return ensemble hits with zero-based document indices."""
        if not texts:
            return []

        function = FunctionConnector(
            feature=self.feature,
            function=self.feature.detect,
            input_type=TextBatch,
            input_feature_type=TextBatch,
            output_feature_type=SdgHits,
            output_type=SdgHits,
        )
        return list(function(TextBatch(dict(enumerate(texts)))).data())

    @classmethod
    def get_service_info(cls) -> ServiceInfo:
        return ServiceInfo.from_connector(
            connector_type=cls,
            identifier="text2sdg",
            name="Text2SDG",
            description="Detect UN Sustainable Development Goals in text.",
        )

    def get_feature_info(self) -> FeatureInfo:
        return self.feature.get_feature_info()
