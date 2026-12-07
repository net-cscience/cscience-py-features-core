# CScience Text to SGD Feature

This is a wrapper around the Text to Sustainable Development Goals (SGD) model from Hugging Face. It provides a simple interface to convert text into structured data that aligns with the SGD framework.
[Text2SGD](https://www.text2sdg.io/) 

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
