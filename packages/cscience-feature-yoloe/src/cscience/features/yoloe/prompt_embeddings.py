import warnings
from dataclasses import dataclass
from itertools import chain
from pathlib import Path
from typing import Annotated
from uuid import uuid4

import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image, ImageOps
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, ValidationError
from ultralytics import YOLOE
from ultralytics.models.yolo.yoloe.predict import YOLOEVPDetectPredictor

from .yoloe_config import EmbeddingMode, YoloeConfig


_NonBlank = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
_Box = tuple[float, float, float, float]


class _Region(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False, strict=True)
    image: _NonBlank
    xyxy: _Box


class _Manifest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: dict[_NonBlank, list[_NonBlank]] = Field(default_factory=dict)
    images: dict[_NonBlank, _NonBlank] = Field(default_factory=dict)
    regions: dict[_NonBlank, Annotated[list[_Region], Field(min_length=1)]] = Field(default_factory=dict)
    image_root: _NonBlank = "."


@dataclass(frozen=True, slots=True)
class _ClassPrompts:
    label: str
    descriptions: list[str]
    crops: list[Path]
    regions: list[tuple[Path, _Box]]


def _crop_files(directory: Path) -> list[Path]:
    if not directory.is_dir():
        raise FileNotFoundError(f"Missing template crop directory: {directory}")
    extensions = {ext for ext, fmt in Image.registered_extensions().items() if fmt in Image.OPEN}
    crops = sorted(p for p in directory.rglob("*") if p.is_file() and p.suffix.lower() in extensions)
    if not crops:
        raise ValueError(f"No readable image formats found in template crop directory: {directory}")
    return crops


def _resolve_crop_root(folder: Path, manifest: _Manifest) -> Path:
    root = Path(manifest.image_root)
    if root.is_absolute() or root == Path(".") or not manifest.images:
        return folder / root

    # Keep all labels in one template set, including for the sibling notebook layout.
    missing = []
    for candidate in (folder / root, folder.parent / root, folder):
        absent = [candidate / name for name in manifest.images.values() if not (candidate / name).is_dir()]
        if absent:
            missing.extend(absent)
            continue
        if candidate == folder:
            warnings.warn(
                f"Using template crops beside the manifest in {folder}. "
                f'Set "image_root": "." to replace the old relative path {manifest.image_root!r}.',
                UserWarning, stacklevel=3,
            )
        return candidate

    raise FileNotFoundError("Missing template crop directories. No single root contains all classes. "
                            "Missing paths: " + ", ".join(map(str, missing)))


def _read_templates(path: Path) -> list[_ClassPrompts]:
    try:
        manifest = _Manifest.model_validate_json(path.read_text(encoding="utf-8-sig"))
    except ValidationError as error:
        raise ValueError(f"Invalid template manifest {path}: {error}") from error
    crop_root = _resolve_crop_root(path.parent, manifest)

    prompts = []
    for label in dict.fromkeys([*manifest.text, *manifest.images, *manifest.regions]):
        descriptions = manifest.text.get(label, [])
        crops = _crop_files(crop_root / manifest.images[label]) if label in manifest.images else []
        regions = [(crop_root / item.image, item.xyxy) for item in manifest.regions.get(label, [])]
        for image, _ in regions:
            if not image.is_file():
                raise FileNotFoundError(f"Missing reference image for {label!r}: {image}")
        if not descriptions and not crops and not regions:
            raise ValueError(f"No descriptions or image crops or regions configured for {label!r} in {path}.")
        prompts.append(_ClassPrompts(label, descriptions, crops, regions))
    if not prompts:
        raise ValueError(f"Configure at least one label under 'text', 'images' or 'regions' in {path}.")
    return prompts


def _encode_image(encoder: YOLOEVPDetectPredictor, path: Path, box: _Box | None) -> torch.Tensor:
    with Image.open(path) as source:
        image = ImageOps.exif_transpose(source).convert("RGB")
    left, top, right, bottom = box or (0, 0, image.width, image.height)
    if not (0 <= left < right <= image.width and 0 <= top < bottom <= image.height):
        raise ValueError(f"Invalid xyxy {box} for {path} ({image.width} x {image.height} pixels)")
    # YOLOE applies its resize and padding to both the reference image and the box.
    encoder.set_prompts({
        "bboxes": np.array([[left, top, right, bottom]], dtype=np.float32),
        "cls": np.array([0], dtype=np.int32),
    })
    return F.normalize(encoder.get_vpe(image).float(), dim=-1)


def _visual_embedding(encoder: YOLOEVPDetectPredictor, prompt: _ClassPrompts) -> torch.Tensor:
    examples = chain(((path, None) for path in prompt.crops), prompt.regions)
    vectors = (_encode_image(encoder, path, box) for path, box in examples)
    total = next(vectors)
    for vector in vectors:
        total += vector
    return F.normalize(total, dim=-1)


@torch.inference_mode()
def _set_classes(model: YOLOE, prompts: list[_ClassPrompts], image_size: int, device: torch.device) -> None:
    phrases = [phrase for prompt in prompts for phrase in prompt.descriptions]
    text = F.normalize(model.get_text_pe(phrases).float(), dim=-1) if phrases else None
    encoder = None
    if any(prompt.crops or prompt.regions for prompt in prompts):
        encoder = YOLOEVPDetectPredictor(overrides={
            "task": model.task, "imgsz": image_size, "device": str(device), "verbose": False, "save": False,
        })
        encoder.setup_model(model=model.model, verbose=False)

    offset = 0
    classes = []
    for prompt in prompts:
        modalities = []
        if text is not None and prompt.descriptions:
            stop = offset + len(prompt.descriptions)
            modalities.append(F.normalize(text[:, offset:stop].mean(dim=1, keepdim=True), dim=-1))
            offset = stop
        if encoder is not None and (prompt.crops or prompt.regions):
            modalities.append(_visual_embedding(encoder, prompt))
        classes.append(F.normalize(torch.stack(modalities).mean(dim=0), dim=-1))
    model.set_classes([prompt.label for prompt in prompts], torch.cat(classes, dim=1).to(next(model.model.parameters())))


def prepare_model(config: YoloeConfig, device: torch.device) -> YOLOE:
    folder = config.template_folder.expanduser().resolve()
    archive = folder / f"{config.template_name}.npz"
    missing = not archive.exists()
    if missing and config.embedding_mode == EmbeddingMode.USE:
        raise FileNotFoundError(f"Missing YOLOE prompt embeddings: {archive}")
    if missing and config.embedding_mode == EmbeddingMode.USE_IF_EXISTS:
        warnings.warn(f"Creating missing YOLOE prompt embeddings: {archive}", UserWarning, stacklevel=2)

    build = missing or config.embedding_mode == EmbeddingMode.CREATE_NEW
    prompts = _read_templates(folder / f"templates-{config.template_name}.json") if build else None
    model = YOLOE(config.model_name).to(device)
    if prompts is None:
        model.load_prompt_embeddings(archive)
    else:
        _set_classes(model, prompts, config.image_size, device)
        temporary = archive.with_name(f".{archive.stem}.{uuid4().hex}.npz")
        try:
            model.save_prompt_embeddings(temporary)
            temporary.replace(archive)
        finally:
            temporary.unlink(missing_ok=True)
    return model
