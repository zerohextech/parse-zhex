"""Exceções da biblioteca."""

from __future__ import annotations


class ZhexError(Exception):
    """Erro base para todos os erros da biblioteca."""


class ZhexFormatError(ZhexError):
    """O conteúdo não segue o formato ``.zhex``."""


class InvalidMagicError(ZhexFormatError):
    """A assinatura ``ZEROHEX.`` não está no início ou no fim do arquivo."""

    def __init__(self, location: str, expected: bytes, actual: bytes) -> None:
        self.location = location
        self.expected = expected
        self.actual = actual
        super().__init__(
            f"assinatura mágica inválida no {location}: "
            f"esperado {expected!r}, encontrado {actual!r}"
        )


class InvalidEncodingError(ZhexFormatError):
    """O corpo do arquivo não pôde ser decodificado como texto UTF-8."""

    def __init__(self, encoding: str, cause: UnicodeDecodeError) -> None:
        self.encoding = encoding
        self.cause = cause
        super().__init__(
            f"corpo do arquivo não é {encoding} válido: {cause.reason} "
            f"na posição {cause.start}"
        )


class IniSyntaxError(ZhexFormatError):
    """O corpo do arquivo contém INI inválido ou incompatível com o PHP."""


class MissingSectionError(ZhexFormatError):
    """Uma seção obrigatória não foi encontrada."""

    def __init__(self, section: str) -> None:
        self.section = section
        super().__init__(f"seção obrigatória ausente: [{section}]")


class MissingKeyError(ZhexFormatError):
    """Uma chave obrigatória não foi encontrada dentro de uma seção."""

    def __init__(self, section: str, key: str) -> None:
        self.section = section
        self.key = key
        super().__init__(f"chave obrigatória ausente: {key} em [{section}]")


class InvalidValueError(ZhexFormatError):
    """O valor de uma chave não respeita o formato esperado."""

    def __init__(self, section: str, key: str, value: str, reason: str) -> None:
        self.section = section
        self.key = key
        self.value = value
        self.reason = reason
        super().__init__(f"valor inválido para {key} em [{section}]: {value!r} ({reason})")
