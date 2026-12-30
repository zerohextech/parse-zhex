"""Interface de linha de comando ``zhex``."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence

from . import __version__
from .exceptions import ZhexError
from .parser import parse_file


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="zhex",
        description="Valida e inspeciona arquivos .zhex (formato ZEROHEX).",
    )
    parser.add_argument("file", metavar="ARQUIVO", help="caminho do arquivo .zhex")
    parser.add_argument(
        "--json",
        action="store_true",
        help="imprime o conteúdo em JSON",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    try:
        document = parse_file(args.file)
    except ZhexError as exc:
        print(f"erro: {exc}", file=sys.stderr)
        return 1
    except OSError as exc:
        print(f"erro ao abrir arquivo: {exc}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(document.to_dict(), ensure_ascii=False))
    else:
        print(f"Arquivo: {args.file}")
        print("Formato: ZEROHEX")
        print(f"Seções: {len(document)}")
        for section, values in document.sections.items():
            print(f"[{section}]")
            for key, value in values.items():
                print(f"  {key} = {value}")
    return 0
