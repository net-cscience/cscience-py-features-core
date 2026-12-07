from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class YoloeDetection:
    """One template match with (left, top, right, bottom) in original image pixels."""

    label: str
    confidence: float
    xyxy: tuple[float, float, float, float]