# CScience workspace maintenance

## Overview

Run `uv run cscience-maintenance --help` from the workspace root to discover the maintenance commands. Use `--help` after a command for its options.

## Public API

| Command | Purpose |
|---|---|
| `build-fixtures` | Generate image crops, WAV files, and serialized fixtures from a source manifest. |
| `to-base64` | Encode one file as plain base64 text or a JSON fixture. |
| `export` | Export workspace sources, Markdown, TOML and a file listing for review. |
| `create-feature-template` | Create a feature package skeleton or preview its paths with `--dry-run`. |

## Usage

```bash
uv run cscience-maintenance build-fixtures --sources resources/fixture-images.csv --package cscience-feature-clip --on-small upscale
uv run cscience-maintenance build-fixtures --sources my-fixtures.json --update-source-info
uv run cscience-maintenance to-base64 --image frame.jpg --format json --out frame.json
uv run cscience-maintenance export --root . --out-dir export
uv run cscience-maintenance create-feature-template --name my-feature --dry-run
```

## Datatypes

A JSON source manifest is an array of fixture records. For example, save this beside a local file named `frame.png`.

```json
[
  {
    "id": "example-frame",
    "package": "cscience-feature-clip",
    "source_type": "local",
    "source": "frame.png",
    "goal_format": "jpg",
    "resolutions": ["640x480", "320x240"],
    "in_source_resolution": true,
    "anchor_x": 0.5,
    "anchor_y": 0.5,
    "goal_format_serialized": "json"
  }
]
```

The builder selects the manifest reader from the `.json` extension. CSV retains its existing resolution columns. Both formats support local paths relative to the manifest, remote URLs, package filtering, source attribution, and the `nsfw` flag. For WAV output, set `goal_format` to `"wav"` and omit image resolutions.

The manifest and the serialized output formats can be chosen independently. Set `goal_format_serialized` to `"base_64.txt"` for raw base64 or `"json"` for `fixture.json`. The JSON payload contains the original source bytes as base64. For source bytes `abc` the payload is `{"encoding":"base64","data":"YWJj"}`. Generated image crops and audio files use the separate `goal_format` setting.

## Configuration

The build uses the current workspace by default. Use `--root` to select another workspace, `--out-dir` to override the generated fixture directory, and `--package` to select one target. Small images can be upscaled with `--on-small upscale`. Pass `--nsfw` to include marked records.

With `--update-source-info`, the builder writes measured dimensions or WAV properties back to the input manifest in its original format. The JSON reader accepts booleans and numbers directly. It also accepts the flat column names and string values used in a CSV record.

## Architecture

The command parser dispatches to the fixture builder, workspace exporter, and feature template generator. Both manifest readers feed the same fixture processing and validation code.

## Development

```bash
uv run pytest packages/cscience-feature-api-maintenance/tests
```

The command tests run the installed console scripts using local image and WAV inputs.

## Design Notes

Existing scripts can continue using `fixtures build-image-fixtures`, `fixtures to-base64`, `exporting`, and `create-feature-template` with their existing options.
