# CScience Text to SGD Feature

This is a gemma wrapper for  using a local LLM.

## Overview

## Architecture

```mermaid
flowchart LR
    A["PIL.Image"] --> B["OcrTesseractConnector"]
    B --> C["PilImageBatch"]
    C --> D["OcrTesseractFeature"]
    D --> E["pytesseract"]
    E --> F["OcrResultBatch"]
    F --> G["OcrResult / OcrResultData"]
    F --> H["Text / TextBatch"]
```

Structured OCR results are the canonical feature output. Converters expose plain text when metadata is not required.

## Public API

### Connector
### Feature


## Datatypes


## Configuration


## Usage


## Development
