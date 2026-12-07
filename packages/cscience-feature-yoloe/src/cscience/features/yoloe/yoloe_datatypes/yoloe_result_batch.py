from cscience.features.api import BatchBase, DatatypeBase
from cscience.features.yoloe import YoloeResultData, YoloeDatatype


class YoloeResultBatch(BatchBase[YoloeResultData], YoloeDatatype[dict[int, YoloeResultData]]):
    """Results indexed by the source keys of a PilImageBatch."""

    def __init__(self, data: dict[int, YoloeResultData]) -> None:
        self._validate_batch_mapping(data)
        if not all(isinstance(result, YoloeResultData) for result in data.values()):
            raise TypeError("YoloeResultBatch values must be YoloeResultData.")
        super().__init__(dict(data))
