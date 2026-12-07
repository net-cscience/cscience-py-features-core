from cscience.features.yoloe import YoloeDetection


@dataclass(frozen=True, slots=True)
class YoloeResultData:
    """Detections and original dimensions of one input image."""

    width: int
    height: int
    detections: tuple[YoloeDetection, ...]
