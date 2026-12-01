from PIL.Image import Image

from cscience.features.api import ConnectorBase, FeatureInfo, FunctionConnector, PilImage, PilImageBatch, ServiceInfo

from .yoloe_config import YoloeConfig
from .yoloe_conversion_provider import YoloeConversionProvider
from .yoloe_datatypes import YoloeResult, YoloeResultBatch, YoloeResultData
from .yoloe_feature import YoloeFeature


class YoloeConnector(ConnectorBase):
    """Detect configured object templates in Pillow images."""

    def __init__(self, config: YoloeConfig) -> None:
        self.feature = YoloeFeature.open(config)
        super().__init__(YoloeConversionProvider(self.feature))
        self._single = FunctionConnector(self.feature, self.feature.classify_batch, PilImage, PilImageBatch,
                                         YoloeResultBatch, YoloeResult)
        self._batch = FunctionConnector(self.feature, self.feature.classify_batch, PilImageBatch, PilImageBatch,
                                        YoloeResultBatch, YoloeResultBatch)

    def classify(self, image: Image) -> YoloeResultData:
        """Return the labelled bounding boxes in one image."""
        return self._single(PilImage(image)).data()

    def classify_batch(self, images: list[Image]) -> dict[int, YoloeResultData]:
        """Return one detection result per input position, including images without matches."""
        if not images:
            return {}
        batch = PilImageBatch(dict(enumerate(images)), require_same_size=False)
        return self._batch(batch).data()

    @classmethod
    def get_service_info(cls) -> ServiceInfo:
        return ServiceInfo.from_connector(connector_type=cls, identifier="yoloe", name="YOLOE Classifier",
                                          description="Template-based object detection in images.")

    def get_feature_info(self) -> FeatureInfo:
        return self.feature.get_feature_info()
