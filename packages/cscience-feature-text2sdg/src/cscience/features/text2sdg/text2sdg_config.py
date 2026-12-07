from cscience.features.api.config.config_base import ConfigBase


class Text2SdgConfig(ConfigBase):
    """Configuration namespace for the Text2SDG feature."""

    @classmethod
    def _default_namespace(cls) -> str:
        return "text2sdg"
