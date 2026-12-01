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


class YoloeResult(YoloeDatatype[YoloeResultData]):
    def __init__(self, data: YoloeResultData) -> None:
        if not isinstance(data, YoloeResultData):
            raise TypeError("YoloeResult expects YoloeResultData.")
        super().__init__(data)


class YoloeResultBatch(BatchBase[YoloeResultData], YoloeDatatype[dict[int, YoloeResultData]]):
    """Results indexed by the source keys of a PilImageBatch."""

    def __init__(self, data: dict[int, YoloeResultData]) -> None:
        self._validate_batch_mapping(data)
        if not all(isinstance(result, YoloeResultData) for result in data.values()):
            raise TypeError("YoloeResultBatch values must be YoloeResultData.")
        super().__init__(dict(data))
