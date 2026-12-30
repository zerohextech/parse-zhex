"""Modelo de documento ``.zhex``."""

from __future__ import annotations

import re
from collections.abc import Iterator, Mapping
from dataclasses import dataclass

from .exceptions import InvalidValueError, MissingKeyError, MissingSectionError

_INT_RE = re.compile(r"^[+-]?\d+$")


@dataclass(frozen=True)
class ZhexDocument:
    """Documento ``.zhex``: seções arbitrárias com chaves/valores string.

    Nenhuma seção ou chave é obrigatória: os nomes são livres e preservam
    maiúsculas/minúsculas (mesmo comportamento do ``parse_ini_string`` do PHP).
    Os valores são sempre strings; use :meth:`get_int` para ler e validar
    inteiros.
    """

    sections: Mapping[str, Mapping[str, str]]

    def __getitem__(self, section: str) -> Mapping[str, str]:
        return self.sections[section]

    def __contains__(self, section: object) -> bool:
        return section in self.sections

    def __iter__(self) -> Iterator[str]:
        return iter(self.sections)

    def __len__(self) -> int:
        return len(self.sections)

    def get(self, section: str, key: str, default: str | None = None) -> str | None:
        """Retorna o valor de ``section``/``key`` ou ``default`` se não existir."""
        values = self.sections.get(section)
        if values is None:
            return default
        return values.get(key, default)

    def require(self, section: str, key: str) -> str:
        """Retorna o valor ou lança :class:`MissingSectionError`/`:class:`MissingKeyError`."""
        values = self.sections.get(section)
        if values is None:
            raise MissingSectionError(section)
        if key not in values:
            raise MissingKeyError(section, key)
        return values[key]

    def get_int(
        self,
        section: str,
        key: str,
        *,
        minimum: int | None = 0,
        maximum: int | None = None,
    ) -> int:
        """Lê e valida um inteiro decimal da seção/chave informada.

        Regras: texto decimal opcionalmente precedido de ``+``/``-`` (sem
        ``1_0``, ``1.5`` ou vazio) e, quando informados, dentro de
        ``[minimum, maximum]``.
        """
        raw = self.require(section, key)
        text = raw.strip()
        if not _INT_RE.match(text):
            raise InvalidValueError(section, key, raw, "deve ser um número inteiro")
        value = int(text)
        if minimum is not None and value < minimum:
            raise InvalidValueError(section, key, raw, f"deve ser >= {minimum}")
        if maximum is not None and value > maximum:
            raise InvalidValueError(section, key, raw, f"deve ser <= {maximum}")
        return value

    def to_dict(self) -> dict[str, dict[str, str]]:
        """Retorna uma cópia das seções como ``dict`` aninhado (pronto para JSON)."""
        return {section: dict(values) for section, values in self.sections.items()}
