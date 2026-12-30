"""Parser para arquivos ``.zhex`` (formato ZEROHEX)."""

from __future__ import annotations

from importlib.metadata import PackageNotFoundError, version

from .exceptions import (
    IniSyntaxError,
    InvalidEncodingError,
    InvalidMagicError,
    InvalidValueError,
    MissingKeyError,
    MissingSectionError,
    ZhexError,
    ZhexFormatError,
)
from .models import ZhexDocument
from .parser import MAGIC, parse_bytes, parse_file

try:
    __version__ = version("parse-zhex")
except PackageNotFoundError:  # pragma: no cover - rodando direto do código-fonte
    __version__ = "0.0.0"

__all__ = [
    "MAGIC",
    "IniSyntaxError",
    "InvalidEncodingError",
    "InvalidMagicError",
    "InvalidValueError",
    "MissingKeyError",
    "MissingSectionError",
    "ZhexDocument",
    "ZhexError",
    "ZhexFormatError",
    "__version__",
    "parse_bytes",
    "parse_file",
]
