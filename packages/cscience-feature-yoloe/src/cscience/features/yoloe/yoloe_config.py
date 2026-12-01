from enum import StrEnum
from pathlib import Path
from typing import Any

from pydantic import Field, field_validator

from cscience.features.api import ConfigBase


class EmbeddingMode(StrEnum):
    CREATE_NEW = "create-new-embedding"
    USE = "use-embedding"
    USE_IF_EXISTS = "use-embedding-if-exists"


class YoloeConfig(ConfigBase):
    """Select a template set, prompt cache policy and inference settings."""

    template_folder: Path = Path("templates")
    template_name: str = "default"
    embedding_mode: EmbeddingMode = EmbeddingMode.USE_IF_EXISTS
    model_name: str = "yoloe-26x-seg.pt"
    image_size: int = Field(default=640, gt=0)
    batch_size: int = Field(default=8, gt=0)
    confidence: float = Field(default=0.05, ge=0, le=1)
    area_penalty: tuple[float, float] | None = None
    preferred_device: str = "cuda"
    force_device: bool = False

    def __init__(self, *, template_name: str = "default", namespace: str | None = None, **data: Any) -> None:
        if namespace is None and template_name != "default":
            namespace = f"yoloe-{template_name}"
        super().__init__(template_name=template_name, namespace=namespace, **data)

    @classmethod
    def _default_namespace(cls) -> str:
        return "yoloe"

    @field_validator("template_name")
    @classmethod
    def _validate_name(cls, name: str) -> str:
        return cls._validate_namespace(name)

    @field_validator("area_penalty")
    @classmethod
    def _validate_penalty(cls, value: tuple[float, float] | None) -> tuple[float, float] | None:
        if value is not None and not 0 <= value[0] < value[1] <= 1:
            raise ValueError("area_penalty must satisfy 0 <= start < end <= 1.")
        return value
