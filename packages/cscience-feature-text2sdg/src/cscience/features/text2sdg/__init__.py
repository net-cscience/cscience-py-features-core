from cscience.features.api import RegistryBase

from .text2sdg_config import Text2SdgConfig
from .text2sdg_connector import Text2SdgConnector
from .text2sdg_conversion_provider import Text2SdgConversionProvider
from .text2sdg_datatypes.sdg_hits import SdgHits
from .text2sdg_datatypes.sdg_hit_data import SdgHitData
from .text2sdg_datatypes.text2sdg_datatype import Text2SdgDatatype
from .text2sdg_feature import Text2SdgFeature

__all__ = [
    "SdgHitData",
    "SdgHits",
    "Text2SdgConfig",
    "Text2SdgConnector",
    "Text2SdgConversionProvider",
    "Text2SdgDatatype",
    "Text2SdgFeature",
]


def register(registry: RegistryBase) -> None:
    registry.register("text2sdg", Text2SdgConversionProvider)
