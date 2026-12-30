"""Permite executar a CLI com ``python -m parse_zhex``."""

from __future__ import annotations

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
