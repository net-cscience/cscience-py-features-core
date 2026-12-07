# CScience Text2SDG Feature

## Overview

Detect United Nations Sustainable Development Goals (SDGs) in a batch of
documents using the [text2sdg](https://www.text2sdg.io/) R ensemble.

## Architecture

`Text2SdgConnector` wraps inputs in a core `TextBatch` and calls
`Text2SdgFeature` through `FunctionConnector`. The feature loads
`text2sdg::detect_sdg()` on first use and wraps its matches in `SdgHits`.
The `text2sdg` entry point registers the conversion provider.

## Public API

| Method | Input | Output |
| --- | --- | --- |
| `detect` | `list[str]` | `list[SdgHitData]`, with one row per ensemble hit |

An empty input or a batch with no matches returns an empty list. Documents
with zero matches produce zero rows.

## Datatypes

| Type | Meaning |
| --- | --- |
| `TextBatch` | Core text batch indexed by integer source keys |
| `SdgHits` | Tuple of `SdgHitData` rows in the backend's result order |
| `SdgHitData` | Source document key, SDG label (e.g. `SDG-13`), ensemble system name, and backend hit number |

`document` is the zero-based input position when calling the connector.
When calling the feature directly, it is the corresponding `TextBatch` key.
`hit` retains its one-based value from R.

## Configuration

`Text2SdgConfig` uses the `text2sdg` namespace and the R package's default
ensemble settings. The connector uses in-memory defaults when no
configuration is provided.

## Usage

```python
from cscience.features.text2sdg import Text2SdgConnector

connector = Text2SdgConnector()
hits = connector.detect([
    "Climate change mitigation requires expanding renewable energy.",
    "This course introduces relational database systems.",
])
for hit in hits:
    print(hit.document, hit.sdg)
```

## Development

Install R and make it discoverable by `rpy2` through `PATH` or `R_HOME`.
Install the R package, then sync and test the feature from the workspace root.

```bash
Rscript -e 'install.packages("text2sdg", repos = "https://cloud.r-project.org")'
uv sync --package cscience-feature-text2sdg
uv run --package cscience-feature-text2sdg python -m unittest discover -s packages/cscience-feature-text2sdg/tests
```

If `rpy2` builds from source, the default build can require R development
headers and a C compiler. The isolated R bridge and model tests require R.
The model test additionally requires the `text2sdg` R package.

### Developer evaluation

Run the labeled corpus separately from the regular test suite.

```bash
uv run --package cscience-feature-text2sdg python packages/cscience-feature-text2sdg/tests/text2sdg_evaluation.py
```

The script prints exact-match rate, micro precision, recall, and F1, plus
per-goal counts and the predicted, missed, and extra labels for each text.
Edit [the corpus](tests/fixtures/text2sdg_evaluation.json) to try your own texts.
The hand-labeled examples provide a development reference. The scores are
informational.

## Design Notes

The Python result exposes the four ensemble columns from
[`detect_sdg()`](https://www.text2sdg.io/reference/detect_sdg.html).
