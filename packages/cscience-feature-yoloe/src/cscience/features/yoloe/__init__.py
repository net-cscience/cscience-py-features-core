from typing import Protocol

from .yoloe_config import EmbeddingMode, YoloeConfig
from .yoloe_connector import YoloeConnector
from .yoloe_conversion_provider import YoloeConversionProvider
from .yoloe_feature import YoloeFeature
from .yoloe_datatypes.yoloe_datatype import YoloeDatatype
from .yoloe_datatypes.yoloe_detection import YoloeDetection
from .yoloe_datatypes.yoloe_result import YoloeResult
from .yoloe_datatypes.yoloe_result_batch import YoloeResultBatch
from .yoloe_datatypes.yoloe_result_data import YoloeResultData

__all__ = [
    "EmbeddingMode", "YoloeConfig", "YoloeConnector", "YoloeConversionProvider", "YoloeDatatype",
    "YoloeDetection", "YoloeFeature", "YoloeResult", "YoloeResultBatch", "YoloeResultData",
]


class _FeatureRegistry(Protocol):
    def register(self, name: str, provider: type[YoloeConversionProvider], /) -> None: ...


def register(registry: _FeatureRegistry) -> None:
    registry.register("yoloe", YoloeConversionProvider)
