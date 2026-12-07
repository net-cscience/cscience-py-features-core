from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class SdgHitData:
    """One ensemble match for a document in the input batch."""

    document: int
    sdg: str
    system: str
    hit: int