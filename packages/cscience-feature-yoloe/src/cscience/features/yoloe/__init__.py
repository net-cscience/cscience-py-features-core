from typing import Protocol

from .yoloe_config import EmbeddingMode, YoloeConfig
from .yoloe_connector import YoloeConnector
from .yoloe_conversion_provider import YoloeConversionProvider
from .yoloe_datatypes import YoloeDatatype, YoloeDetection, YoloeResult, YoloeResultBatch, YoloeResultData
from .yoloe_feature import YoloeFeature

__all__ = [
    "EmbeddingMode", "YoloeConfig", "YoloeConnector", "YoloeConversionProvider", "YoloeDatatype",
    "YoloeDetection", "YoloeFeature", "YoloeResult", "YoloeResultBatch", "YoloeResultData",
]


class _FeatureRegistry(Protocol):
    def register(self, name: str, provider: type[YoloeConversionProvider], /) -> None: ...


def register(registry: _FeatureRegistry) -> None:
    registry.register("yoloe", YoloeConversionProvider)
