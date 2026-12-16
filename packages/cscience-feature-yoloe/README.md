# CScience YOLOE Classifier

## Overview

`cscience-feature-yoloe` detects objects defined by a named template set. Each detection contains the template label, confidence and bounding box. A label can combine descriptions, reference crops and boxed regions in full images.

## Architecture

`YoloeConnector` uses the core `PilImage`, `PilImageBatch` and `FunctionConnector` conversions. `YoloeFeature` runs the configured YOLOE checkpoint on each batch. The `cscience.features` entry point is `yoloe`.

## Public API

| Operation | Input | Output |
|---|---|---|
| `YoloeConnector.classify(image)` | Pillow image | `YoloeResultData` |
| `YoloeConnector.classify_batch(images)` | List of Pillow images, including mixed sizes | `dict[int, YoloeResultData]` keyed by zero-based input position |
| `YoloeFeature.classify_batch(images)` | Core `PilImageBatch` | `YoloeResultBatch` retaining the supplied integer keys |

## Datatypes

`YoloeResultData` contains the image `width`, `height` and a tuple of `detections`. Each `YoloeDetection` contains `label`, `confidence` and `xyxy`. The four floats give the left, top, right and bottom edges in original image pixels, with the origin at the top left. An image with no matches keeps its result and has an empty tuple. An empty input list returns `{}`.

## Configuration

Set `template_folder` to the directory containing `templates-<name>.json` and set `template_name` to `<name>`. For example, `templates-mvk.json` can contain

```json
{
  "text": {
    "coral": ["A coral in the ocean", "A coral reef in the ocean"],
    "fish": ["A reef fish swimming in the ocean"]
  },
  "images": {"coral": "coral", "fish": "fish"},
  "image_root": "."
}
```

With this layout, `templates-mvk.json`, `coral/` and `fish/` are siblings in `template_folder`. For example, put a reference crop in `<template_folder>/coral/reef.jpg`. Omitting `image_root` also selects this layout. Each image directory must contain at least one Pillow-readable image. The loader includes subdirectories.

For a relative root such as `templates/mvk/`, YOLOE checks that path under the manifest directory and then under its parent for the notebook layout. It selects the first root containing all configured class directories. If only the manifest directory itself has all classes, YOLOE uses it and warns about the old path. Absolute roots are used exactly as configured.

### Contextual visual prompts

Use `regions` to keep the surroundings of an object visible to YOLOE. For example, the following manifest uses two fish from the same reference frame.

```json
{
  "image_root": "frames",
  "regions": {
    "fish": [
      {"image": "reef.png", "xyxy": [125, 53, 201, 104]},
      {"image": "reef.png", "xyxy": [320, 120, 405, 200]}
    ]
  }
}
```

Each `image` is resolved under `image_root`. Supply `[left, top, right, bottom]` in pixels of the full image after EXIF orientation, measured from the top left. Coordinates must be finite and satisfy `0 ≤ left < right ≤ width` and `0 ≤ top < bottom ≤ height`. YOLOE scales the box when it resizes the reference. Each region contributes one normalized visual vector. Files listed through `images` still use the entire crop. A class pools all its visual examples together, then gives the visual and text means equal weight when both are present.

### Prompt caches

Each connector initialization applies `embedding_mode` to `<template_folder>/<name>.npz`.

| Mode | Behavior |
|---|---|
| `create-new-embedding` | Build from the manifest and atomically replace the archive after a successful build. |
| `use-embedding` | Load the archive. A missing file raises `FileNotFoundError`. |
| `use-embedding-if-exists` (default) | Load an existing archive. If missing, emit a Python warning, build and save it. |

Loading requires only a compatible checkpoint and archive. Invalid or incompatible archives raise an error. Use `create-new-embedding` after editing descriptions, images or boxes.

| Inference setting | Default | Meaning |
|---|---|---|
| `model_name` | `yoloe-26x-seg.pt` | Prompt-capable YOLOE checkpoint name or local path as a string |
| `image_size` | `640` | Inference size for visual prompts and target images |
| `batch_size` | `8` | Maximum target images per prediction call |
| `confidence` | `0.05` | Minimum detection confidence |
| `area_penalty` | `None` | Optional pair of box-area fractions. Between the two fractions the confidence multiplier decreases linearly from one to zero. |
| `preferred_device`, `force_device` | `"cuda"`, `False` | Use the core device resolver, with CPU fallback by default. |

To reproduce the notebooks’ large-box filtering, set `area_penalty=(0.80, 0.98)`. The filter applies the confidence threshold again and returns detections in descending adjusted confidence.

## Usage

From the repository root, install the package with `uv sync --package cscience-feature-yoloe`. Ultralytics can download the checkpoint and the text encoder on first use. For offline inference, make the local checkpoint and the matching NPZ available in advance.

```python
from PIL import Image

from cscience.features.yoloe import YoloeConfig, YoloeConnector

config = YoloeConfig.load_defaults(overrides={
    "template_folder": "config",
    "template_name": "mvk",
    "embedding_mode": "use-embedding-if-exists",
})
detector = YoloeConnector(config)

with Image.open("frame.jpg") as image:
    for detection in detector.classify(image).detections:
        print(detection.label, detection.confidence, detection.xyxy)

with Image.open("frame-1.jpg") as first, Image.open("frame-2.jpg") as second:
    by_image = detector.classify_batch([first, second])
    print(by_image[1].detections)
```

For the surgical instrument templates, use `template_name="lhe"` with `templates-lhe.json` and the corresponding crop folders.

## Development

```bash
uv run pytest packages/cscience-feature-yoloe/tests
uv build --package cscience-feature-yoloe
```

The package tests exercise the public connector, real Pillow images, Ultralytics result objects and the cache lifecycle. Set `YOLOE_TEST_CHECKPOINT` to a local prompt-capable checkpoint to also run the offline inference test. It builds a visual template from a crop of Ultralytics’ bundled bus image, detects the bus and reloads the saved embedding.

## Design Notes

- Each crop is a full-image visual prompt. Within each modality, the encoder normalizes each vector, averages the vectors for a label and normalizes the result. When a label has both modalities, text and visual embeddings contribute equally to its final unit vector.
- Archives use Ultralytics’ native YOLOE NPZ format. Caches built by the notebooks can be copied directly beside the manifest and named `<name>.npz`.
- Named sets default to separate feature namespaces such as `yoloe-mvk` and `yoloe-lhe`. Connectors opened in the same namespace share its active model. Give configurations distinct explicit `namespace` values to keep variants of the same template set active concurrently.
