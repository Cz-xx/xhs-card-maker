"""Command-line interface for xhs-card-maker."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__
from .core import THEMES, make_cards


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="xhs-card-maker",
        description="Turn Markdown/text into 1080x1440 PNG text cards "
                    "(Xiaohongshu 3:4). 把文字做成小红书图文卡片。")
    parser.add_argument("--version", action="version",
                        version=f"xhs-card-maker {__version__}")
    parser.add_argument("input", nargs="?",
                        help="Markdown/text file (# title, ## section, - bullets)")
    parser.add_argument("-o", "--output", default="cards",
                        help="Output directory (default: cards)")
    parser.add_argument("--theme", choices=sorted(THEMES), default="cream",
                        help="Colour theme (default: cream)")
    parser.add_argument("--footer", default="",
                        help="Footer text on every card, e.g. '@my-account'")
    parser.add_argument("--no-cover", action="store_true",
                        help="Skip the cover card")
    parser.add_argument("--prefix", default="card",
                        help="Output filename prefix (default: card)")
    parser.add_argument("--font", help="Path to a .ttf/.ttc CJK font file")
    parser.add_argument("--list-themes", action="store_true",
                        help="List available themes and exit")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.list_themes:
        for name in sorted(THEMES):
            print(name)
        return 0
    if not args.input:
        print("error: give an input .md/.txt file (or --list-themes)", file=sys.stderr)
        return 2
    path = Path(args.input)
    if not path.exists():
        print(f"error: input not found: {path}", file=sys.stderr)
        return 2
    text = path.read_text(encoding="utf-8")
    if not text.strip():
        print("error: input file is empty", file=sys.stderr)
        return 2
    paths = make_cards(text, args.output, theme_name=args.theme,
                       footer=args.footer, cover=not args.no_cover,
                       font_path=args.font, prefix=args.prefix)
    for p in paths:
        print(p)
    print(f"Done: {len(paths)} card(s) in {args.output}/ (theme: {args.theme})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
