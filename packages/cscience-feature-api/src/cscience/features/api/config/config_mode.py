from enum import StrEnum


class ConfigMode(StrEnum):
    """Define how a feature configuration uses storage."""

    UNIFIED_CONFIG = "unified"
    CONFIG_PER_FEATURE = "per-feature"
    IN_MEMORY = "in-memory"