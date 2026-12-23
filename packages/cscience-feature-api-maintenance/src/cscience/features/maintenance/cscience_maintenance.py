"""Command-line interface for CScience workspace maintenance."""

import argparse
from collections.abc import Sequence


def build_parser() -> argparse.ArgumentParser:
    from exporting import cli as exporting
    from cscience.fixtures import cli as fixtures
    from templating import cli as templating

    parser = argparse.ArgumentParser(prog="cscience-maintenance", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    fixtures.add_build_image_fixtures_parser(commands, name="build-fixtures")
    fixtures.add_to_base64_parser(commands, aliases=())
    exporting.configure_parser(commands.add_parser("export", help="Export workspace sources for review."))
    templating.configure_parser(commands.add_parser("create-feature-template", help="Create a feature package skeleton."))
    return parser


def dispatch(parser: argparse.ArgumentParser, argv: Sequence[str] | None = None) -> None:
    args = parser.parse_args(argv)
    try:
        args.handler(args)
    except (OSError, ValueError, RuntimeError) as error:
        parser.exit(1, f"{parser.prog}: {error}\n")


def main(argv: Sequence[str] | None = None) -> None:
    dispatch(build_parser(), argv)


if __name__ == "__main__":
    main()
