from dataclasses import dataclass

from .sdg_hit_data import SdgHitData
from .text2sdg_datatype import Text2SdgDatatype





class SdgHits(Text2SdgDatatype[tuple[SdgHitData, ...]]):
    """The ordered ensemble hits for a batch, which may be empty."""
