"""Implementação do parser ``.zhex`` (formato ZEROHEX).

Estrutura do arquivo (o marcador é o texto ASCII literal, não bytes binários
decodificados)::

    0x5A45524F4845582E          # marcador de cabeçalho
    [qualquer_secao]
    chave=valor
    ...
    0x5A45524F4845582E          # marcador de rodapé

O corpo é um INI UTF-8 compatível com ``parse_ini_string($corpo, true)`` do PHP
(no modo padrão, que devolve strings). Detalhes do subconjunto aceito:

- Nomes de seção e de chave são livres, não há seções/chaves obrigatórias e
  maiúsculas/minúsculas são preservadas (como no PHP).
- Linhas em branco e linhas iniciadas por ``;`` ou ``#`` são ignoradas.
- ``;`` inicia comentário de fim de linha fora de aspas; ``#`` só é comentário
  no início da linha (igual ao PHP).
- Valores entre aspas duplas (``"..."``) aceitam ``\\"`` e ``\\\\``; aspas
  simples (``'...'``) são literais. O valor entre aspas pode conter ``;`` e
  ``=``.
- Valores sem aspas não podem conter ``=`` nem aspas, e palavras reservadas do
  PHP (``true``, ``false``, ``yes``, ``no``, ``on``, ``off``, ``null``,
  ``none``) precisam estar entre aspas — assim o valor lido é idêntico nos dois
  parsers.
- Chaves duplicadas: a última vence. Seções duplicadas são mescladas.
- Toda chave deve estar dentro de uma seção (o PHP aceita chaves globais, mas o
  formato ``.zhex`` não).
"""

from __future__ import annotations

from pathlib import Path
from types import MappingProxyType

from .exceptions import (
    IniSyntaxError,
    InvalidEncodingError,
    InvalidMagicError,
)
from .models import ZhexDocument

# Marcador literal como aparece no arquivo (18 bytes ASCII).
# Decodificado em hex, 5A45524F4845582E = "ZEROHEX.".
MAGIC = b"0x5A45524F4845582E"
_ENCODING = "utf-8"
_TRAILING_WHITESPACE = b" \t\r\n"
_PHP_RESERVED_WORDS = frozenset({"true", "false", "yes", "no", "on", "off", "null", "none"})


def parse_bytes(data: bytes | bytearray | memoryview) -> ZhexDocument:
    """Faz o parse de um arquivo ``.zhex`` a partir dos bytes.

    Espaços em branco depois do rodapé (ex.: newline final do editor) são
    tolerados; qualquer outro byte depois do rodapé é rejeitado.

    Raises:
        InvalidMagicError: cabeçalho ou rodapé ``0x5A45524F4845582E`` ausente/incorreto.
        InvalidEncodingError: corpo não é UTF-8 válido.
        IniSyntaxError: corpo não é um INI válido/compatível com o PHP.
    """
    raw_bytes = bytes(data)

    if not raw_bytes.startswith(MAGIC):
        raise InvalidMagicError("início", MAGIC, raw_bytes[: len(MAGIC)])

    trimmed = raw_bytes.rstrip(_TRAILING_WHITESPACE)
    if len(trimmed) < 2 * len(MAGIC) or not trimmed.endswith(MAGIC):
        actual = trimmed[-len(MAGIC) :] if trimmed else b""
        raise InvalidMagicError("fim", MAGIC, actual)

    body_bytes = trimmed[len(MAGIC) : -len(MAGIC)]
    try:
        body = body_bytes.decode(_ENCODING)
    except UnicodeDecodeError as exc:
        raise InvalidEncodingError(_ENCODING, exc) from exc

    sections = _parse_ini(body)
    frozen = MappingProxyType(
        {name: MappingProxyType(values) for name, values in sections.items()}
    )
    return ZhexDocument(sections=frozen)


def parse_file(path: str | Path) -> ZhexDocument:
    """Faz o parse de um arquivo ``.zhex`` no disco."""
    return parse_bytes(Path(path).read_bytes())


def _parse_ini(text: str) -> dict[str, dict[str, str]]:
    sections: dict[str, dict[str, str]] = {}
    current: dict[str, str] | None = None

    for lineno, raw_line in enumerate(text.splitlines(), start=1):
        line = raw_line.strip()
        if not line or line.startswith((";", "#")):
            continue

        if line.startswith("["):
            section = _parse_section_header(line, lineno)
            current = sections.setdefault(section, {})
            continue

        if "=" not in line:
            raise IniSyntaxError(
                f"linha {lineno}: esperado 'chave=valor' ou '[seção]': {raw_line!r}"
            )
        if current is None:
            raise IniSyntaxError(
                f"linha {lineno}: chave fora de qualquer seção: {raw_line!r}"
            )

        raw_key, raw_value = line.split("=", 1)
        key = _validate_key(raw_key, lineno)
        current[key] = _parse_value(raw_value, lineno)

    return sections


def _parse_section_header(line: str, lineno: int) -> str:
    end = line.find("]")
    if end == -1:
        raise IniSyntaxError(f"linha {lineno}: cabeçalho de seção sem ']': {line!r}")

    name = line[1:end]
    if not name.strip():
        raise IniSyntaxError(f"linha {lineno}: nome de seção vazio")
    if any(ch in name for ch in "[];"):
        raise IniSyntaxError(f"linha {lineno}: nome de seção inválido: {name!r}")

    rest = line[end + 1 :].strip()
    if rest and not rest.startswith(";"):
        raise IniSyntaxError(
            f"linha {lineno}: texto inesperado após '[{name}]': {rest!r}"
        )
    return name


def _validate_key(raw_key: str, lineno: int) -> str:
    key = raw_key.strip()
    if not key:
        raise IniSyntaxError(f"linha {lineno}: chave vazia")
    if any(ch in key for ch in "\"';"):
        raise IniSyntaxError(
            f"linha {lineno}: aspas ou ';' não são permitidos em chaves: {key!r}"
        )
    if key.lower() in _PHP_RESERVED_WORDS:
        raise IniSyntaxError(
            f"linha {lineno}: {key!r} é palavra reservada do PHP e não pode ser chave"
        )
    return key


def _parse_value(raw_value: str, lineno: int) -> str:
    value = raw_value.lstrip()
    if value.startswith('"'):
        return _parse_double_quoted(value, lineno)
    if value.startswith("'"):
        return _parse_single_quoted(value, lineno)
    return _parse_unquoted(value, lineno)


def _parse_double_quoted(value: str, lineno: int) -> str:
    out: list[str] = []
    i = 1
    closed = False
    while i < len(value):
        ch = value[i]
        if ch == "\\":
            if i + 1 >= len(value):
                break
            nxt = value[i + 1]
            if nxt in ('"', "\\"):
                out.append(nxt)
            else:
                # O PHP mantém escapes desconhecidos como barra invertida + char.
                out.append("\\")
                out.append(nxt)
            i += 2
            continue
        if ch == '"':
            closed = True
            i += 1
            break
        out.append(ch)
        i += 1

    if not closed:
        raise IniSyntaxError(f"linha {lineno}: aspas duplas não fechadas")
    _ensure_only_comment_after(value[i:], lineno)
    return "".join(out)


def _parse_single_quoted(value: str, lineno: int) -> str:
    end = value.find("'", 1)
    if end == -1:
        raise IniSyntaxError(f"linha {lineno}: aspas simples não fechadas")
    _ensure_only_comment_after(value[end + 1 :], lineno)
    return value[1:end]


def _ensure_only_comment_after(rest_raw: str, lineno: int) -> None:
    rest = rest_raw.strip()
    if rest and not rest.startswith(";"):
        raise IniSyntaxError(
            f"linha {lineno}: texto inesperado após o valor entre aspas: {rest!r}"
        )


def _parse_unquoted(value: str, lineno: int) -> str:
    comment_start = value.find(";")
    if comment_start != -1:
        value = value[:comment_start]
    value = value.rstrip()

    if not value:
        return ""
    if "=" in value:
        raise IniSyntaxError(
            f"linha {lineno}: valor sem aspas contém '='; coloque o valor entre aspas: "
            f"{value!r}"
        )
    if any(ch in value for ch in "\"'"):
        raise IniSyntaxError(
            f"linha {lineno}: valor sem aspas contém aspas; coloque o valor inteiro "
            f"entre aspas: {value!r}"
        )
    if value.lower() in _PHP_RESERVED_WORDS:
        raise IniSyntaxError(
            f"linha {lineno}: {value!r} é palavra reservada do PHP; "
            f"coloque o valor entre aspas"
        )
    return value
