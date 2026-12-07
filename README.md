# CScience Python Features Core

A modular Python workspace for media feature extraction, datatype conversion, and connector-based integration. The workspace separates feature-independent API contracts from model-backed feature packages.

## Workspace Architecture

```mermaid
flowchart LR
    A["Application<br/>Python or .NET bridge"] --> B["Connector"]
    B --> C["FunctionConnector"]
    C --> D["ConversionRegistry"]
    D --> E["Feature input datatype"]
    E --> F["Feature"]
    F --> G["Feature output datatype"]
    G --> D
    D --> H["Core output datatype"]
    H --> A

    API["cscience-feature-api"] -. contracts .-> B
    API -. datatypes .-> D
    API -. lifecycle .-> F
```

The API package defines the common contracts. Feature packages provide model-specific datatypes, converters, feature implementations, and public connectors.

## Packages

| Package | Namespace | Purpose |
|---|---|---|
| `cscience-feature-api` | `core` | Shared datatypes, conversion registry, connectors, configuration, and feature lifecycle |
| `cscience-feature-clip` | `clip` | OpenCLIP text and image embeddings |
| `cscience-feature-clip-spatial` | `clip_spatial` | Region-based image embeddings and text-to-region scoring |
| `cscience-feature-asr-whisper` | `asr_whisper` | Whisper speech recognition with audio decoding and resampling |
| `cscience-feature-nsfw-image` | `nsfw_image` | Image safety classification and NSFW scores |
| `cscience-feature-ocr-tesseract` | `ocr_tesseract` | Tesseract OCR for single images and batches |
| [`cscience-feature-text2sdg`](packages/cscience-feature-text2sdg/) | `text2sdg` | Detection of UN Sustainable Development Goals in text using R |
| [`cscience-feature-yoloe`](packages/cscience-feature-yoloe/) | `yoloe` | Object detection with text and image templates for single images and batches |

Each package contains its own `README.md` with the same structure.

## Core Concepts

### Datatypes

Feature boundaries use datatype classes rather than raw Python values.

```mermaid
classDiagram
    class DatatypeBase {
        +data()
    }

    class NamespaceDatatype {
        +namespace
    }

    class StructuralMixin {
        <<mixin>>
        +validation
        +accessors
    }

    class ConcreteDatatype

    DatatypeBase <|-- NamespaceDatatype
    StructuralMixin <|-- ConcreteDatatype
    NamespaceDatatype <|-- ConcreteDatatype
```

A concrete datatype combines exactly one namespace datatype with zero or more namespace-neutral structural or semantic mixins.

### Conversions

Converters are registered by feature class and source/target datatype. Lookup first checks the active feature and then falls back to core conversions.

```mermaid
flowchart LR
    A["Public datatype"] --> B["Input converter"]
    B --> C["Feature datatype"]
    C --> D["Feature method"]
    D --> E["Feature result datatype"]
    E --> F["Output converter"]
    F --> G["Public datatype"]
```

### Feature lifecycle

`FeatureBase` creates one feature instance per configuration namespace. Configuration identity is namespace-based, allowing separate model instances such as `clip` and `clip-large`.

## Installation

The workspace requires Python 3.13.

```bash
uv sync
```

GPU-enabled Torch packages use the configured PyTorch CUDA index on Linux and Windows.
See the [Text2SDG setup](packages/cscience-feature-text2sdg/#development)
before using `--all-packages` or `--extra text2sdg`. Both install the
Text2SDG package, which requires R.

## Basic Usage

```python
from cscience.features.clip import ClipConnector
from cscience.features.clip.clip_config import ClipConfig

connector = ClipConnector(ClipConfig())
embedding = connector.text("a red industrial robot")
```

Use package connectors for normal Python values. Use feature classes and datatypes directly when building internal pipelines or custom conversion graphs.

## Development

Before running the CLIP and CLIP Spatial image tests on a fresh checkout, generate the JPEG fixtures from the repository root.

```bash
uv run cscience-maintenance build-fixtures --sources resources/fixture-images.csv --package cscience-feature-clip --on-small upscale
uv run cscience-maintenance build-fixtures --sources resources/fixture-images.csv --package cscience-feature-clip-spatial --on-small upscale
```

The commands populate each package’s `tests/fixtures/images-gen/` directory. Upscaling produces the requested test sizes even for small source photos, including the 640×480 bird/cat fixture.

Use `uv run cscience-maintenance --help` to list all maintenance commands. The [maintenance guide](packages/cscience-feature-api-maintenance/README.md) includes the JSON fixture format and examples.

Run the complete workspace test suite:

```bash
uv run pytest
```

Run one package:

```bash
uv run pytest packages/cscience-feature-clip/tests
```

Validate package documentation:

```bash
uv run pytest packages/cscience-feature-api-maintenance/tests/test_package_readmes.py
```

### PyCharm debugging

Open the repository root as the PyCharm project. Set the project interpreter
to the existing root environment at `.venv/Scripts/python.exe` on Windows or
`.venv/bin/python` on Linux and macOS. All modules inherit this interpreter.
For an existing run/debug configuration with an explicit interpreter, select
**Use SDK of module** in **Run → Edit Configurations**.

## Design Notes

Use the following toolchain implementation new features:
- Library `UnitTest` for unit tests
- Use one class per file.
- Each feature is implemented under `src/cscience/features/<feature_name>`.
- Each feature contains the following components:
  - `feature.py` doing the actual feature embedding, scoring, classification, etc.
  - `feature_connector.py` is the connector to the feature datatype and the public API
  - `feature_config.py` provides the configuration for the feature and defaults
  - `feature_datatypes/` contains the datatypes in extension of the core datatypes
  - `feature_conversion_provider.py` provides the conversions between datatypes, overriding the core conversions.

Use the folloing design patterns when adding new features:

## Documentation Convention

Every directory under `packages/` containing a `pyproject.toml` must also contain a `README.md` with these sections:

1. Overview
2. Architecture
3. Public API
4. Datatypes
5. Configuration
6. Usage
7. Development
8. Design Notes

Use `README_TEMPLATE.md` when adding a package. The documentation test enforces file presence and section names.
