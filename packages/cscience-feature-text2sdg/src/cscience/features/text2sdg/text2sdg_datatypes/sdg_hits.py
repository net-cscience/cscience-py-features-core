from dataclasses import dataclass

from .text2sdg_datatype import Text2SdgDatatype


@dataclass(frozen=True, slots=True)
class SdgHitData:
    """One ensemble match for a document in the input batch."""

    document: int
    sdg: str
    system: str
    hit: int


class SdgHits(Text2SdgDatatype[tuple[SdgHitData, ...]]):
    """The ordered ensemble hits for a batch, which may be empty."""
