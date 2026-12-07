from dataclasses import dataclass

from cscience.features.api import BatchBase, DatatypeBase


@dataclass(frozen=True, slots=True)
class YoloeDetection:
    """One template match with (left, top, right, bottom) in original image pixels."""

    label: str
    confidence: float
    xyxy: tuple[float, float, float, float]


@dataclass(frozen=True, slots=True)
class YoloeResultData:
    """Detections and original dimensions of one input image."""

    width: int
    height: int
    detections: tuple[YoloeDetection, ...]


class YoloeDatatype[T](DatatypeBase[T]):
    namespace = "yoloe"


