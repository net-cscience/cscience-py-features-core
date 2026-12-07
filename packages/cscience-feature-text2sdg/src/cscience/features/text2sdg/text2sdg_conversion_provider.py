from cscience.features.api import ConversionProviderBase, Converter

from .text2sdg_datatypes.sdg_hits import SdgHits


def sdg_hits_passthrough(hits: SdgHits) -> SdgHits:
    return hits


class Text2SdgConversionProvider(ConversionProviderBase):
    """Register feature-specific conversions for Text2SDG."""

    def register_converters(self) -> list[Converter]:
        return [
            Converter[SdgHits, SdgHits](
                name="sdg_hits_passthrough",
                source=self._feature,
                function=sdg_hits_passthrough,
                input_type=SdgHits,
                output_type=SdgHits,
            ),
        ]
