# CScience workspace maintenance

## Overview

Run `uv run cscience-maintenance --help` from the workspace root. [CScience Fixtures](https://github.com/net-cscience/cscience-fixtures) provides the media catalogue, processing code and standalone `fixtures` command.

## Public API

| Subcommand | Purpose |
|---|---|
| `build-fixtures` | Delegate to `fixtures build` for image crops, WAV files and serialized bytes. |
| `to-base64` | Delegate to `fixtures to-base64` for text or JSON output. |
| `export` | Export workspace sources, Markdown, TOML and a file listing. |
| `create-feature-template` | Create a package skeleton or preview its paths with `--dry-run`. |

## Usage

```bash
uv run fixtures list --label core-smoke
uv run cscience-maintenance build-fixtures --package cscience-feature-clip --on-small upscale
uv run cscience-maintenance build-fixtures --sources my-fixtures.json --update-source-info
uv run cscience-maintenance to-base64 --image frame.jpg --format json --out frame.json
uv run cscience-maintenance export --root . --out-dir export
uv run cscience-maintenance create-feature-template --name my-feature --dry-run
```

## Datatypes

The [fixture guide](https://github.com/net-cscience/cscience-fixtures#build-test-variants) documents CSV and JSON recipes. `fixtures install` copies original files for experiments.

## Configuration

The builder uses the packaged recipes by default. Use `--sources` for your own manifest, `--root` for a different workspace or `--out-dir` to override the generated directory. `--offline` prohibits fixture downloads.

## Architecture

The maintenance parser registers fixture commands from `cscience.fixtures.cli` alongside the workspace exporter and template generator.

## Development

```bash
uv run pytest packages/cscience-feature-api-maintenance/tests
```

Tests exercise the console scripts and verify that the delegated commands work with local inputs. The fixtures repository tests catalogue integrity, downloads and media processing.

## Design Notes

Keep the fixture dependency in the development environment. Feature runtime packages can be installed independently. Existing scripts can use `fixtures build-image-fixtures`, `fixtures to-base64`, `exporting` and `create-feature-template`.
