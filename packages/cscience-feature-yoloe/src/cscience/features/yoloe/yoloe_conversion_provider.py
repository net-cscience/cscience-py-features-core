from cscience.features.api import ConversionProviderBase, Converter

from .yoloe_datatypes import YoloeResult, YoloeResultBatch


def _single_result(batch: YoloeResultBatch) -> YoloeResult:
    if batch.batch_size() != 1:
        raise ValueError(f"Expected one YOLOE image result, got {batch.batch_size()}.")
    return YoloeResult(next(iter(batch.data().values())))


class YoloeConversionProvider(ConversionProviderBase):
    """Convert the canonical batch output for the single and batch operations."""

    def register_converters(self) -> list[Converter]:
        return [
            Converter("yoloe_batch_to_result", self._feature, _single_result, YoloeResultBatch, YoloeResult),
            Converter("yoloe_batch_passthrough", self._feature, lambda batch: batch, YoloeResultBatch, YoloeResultBatch),
        ]
