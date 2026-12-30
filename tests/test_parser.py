from __future__ import annotations

from pathlib import Path

import pytest

from parse_zhex import (
    MAGIC,
    IniSyntaxError,
    InvalidEncodingError,
    InvalidMagicError,
    InvalidValueError,
    MissingKeyError,
    MissingSectionError,
    parse_bytes,
    parse_file,
)

SAMPLE_INI = """[auth]
codename={237F0002-99CA-4458-AB1A-F7966B29135C}
zerohex=

[whats]
name=ZERO-HEX-4722

[tempos]
espera_min=60
espera_max=180
intervalo_contato_min=120
intervalo_contato_max=300

[limites]
respostas_por_hora=4
"""

SAMPLE_SECTIONS = {
    "auth": {
        "codename": "{237F0002-99CA-4458-AB1A-F7966B29135C}",
        "zerohex": "",
    },
    "whats": {"name": "ZERO-HEX-4722"},
    "tempos": {
        "espera_min": "60",
        "espera_max": "180",
        "intervalo_contato_min": "120",
        "intervalo_contato_max": "300",
    },
    "limites": {"respostas_por_hora": "4"},
}


def make_file(ini: str = SAMPLE_INI, *, prefix: bytes = MAGIC, suffix: bytes = MAGIC) -> bytes:
    return prefix + b"\n" + ini.encode("utf-8") + suffix


def test_constante_magic_e_o_marcador_literal() -> None:
    assert MAGIC == b"0x5A45524F4845582E"


def test_parse_bytes_arquivo_valido() -> None:
    doc = parse_bytes(make_file())

    assert doc.to_dict() == SAMPLE_SECTIONS
    assert doc["auth"]["codename"] == "{237F0002-99CA-4458-AB1A-F7966B29135C}"
    assert doc["auth"]["zerohex"] == ""
    assert doc["whats"]["name"] == "ZERO-HEX-4722"
    assert doc.get_int("tempos", "espera_min") == 60
    assert doc.get_int("tempos", "espera_max") == 180
    assert doc.get_int("tempos", "intervalo_contato_min") == 120
    assert doc.get_int("tempos", "intervalo_contato_max") == 300
    assert doc.get_int("limites", "respostas_por_hora") == 4


def test_secoes_e_chaves_sao_livres() -> None:
    ini = (
        "[minha_secao]\n"
        "qualquer_chave=qualquer valor\n"
        "OutraChave=123\n"
        "\n"
        "[OutraSecao]\n"
        "nome=teste\n"
    )

    doc = parse_bytes(make_file(ini))

    assert doc.to_dict() == {
        "minha_secao": {"qualquer_chave": "qualquer valor", "OutraChave": "123"},
        "OutraSecao": {"nome": "teste"},
    }


def test_nenhuma_secao_e_obrigatoria() -> None:
    doc = parse_bytes(make_file("[so_uma]\nx=y\n"))

    assert doc.to_dict() == {"so_uma": {"x": "y"}}


def test_corpo_vazio_ou_so_comentarios_e_valido() -> None:
    for ini in ("", "\n\n", "; comentario\n# outro\n"):
        doc = parse_bytes(make_file(ini))
        assert doc.to_dict() == {}
        assert len(doc) == 0


def test_valores_sao_sempre_strings() -> None:
    doc = parse_bytes(make_file("[s]\nnumero=60\nzero=0\n"))

    assert doc["s"]["numero"] == "60"
    assert isinstance(doc["s"]["numero"], str)
    assert doc["s"]["zero"] == "0"


def test_secao_mantem_maiusculas_e_espacos_como_no_php() -> None:
    ini = "[MinhaSecao]\nChaveMaiuscula=Valor\n[ minha secao ]\na=1\n"

    doc = parse_bytes(make_file(ini))

    assert doc["MinhaSecao"]["ChaveMaiuscula"] == "Valor"
    assert doc[" minha secao "]["a"] == "1"


def test_variantes_de_quebra_de_linha_e_espacos() -> None:
    crlf = SAMPLE_INI.replace("\n", "\r\n")
    raw = MAGIC + b"\r\n" + crlf.encode("utf-8") + b"\r\n" + MAGIC + b"\r\n\t "

    doc = parse_bytes(raw)

    assert doc.to_dict() == SAMPLE_SECTIONS


def test_comentarios_e_espacos() -> None:
    ini = (
        "; comentario\n"
        "   # comentario indentado\n"
        "[s] ; comentario na secao\n"
        "  chave  =  valor com espaco  \n"
        "a=hello ; comentario\n"
        "b=60;sem espaco\n"
        "c=hello # nao e comentario inline\n"
        "d=;so comentario\n"
        "e= ; tambem\n"
    )

    doc = parse_bytes(make_file(ini))

    assert doc.to_dict() == {
        "s": {
            "chave": "valor com espaco",
            "a": "hello",
            "b": "60",
            "c": "hello # nao e comentario inline",
            "d": "",
            "e": "",
        }
    }


def test_valores_entre_aspas_duplas() -> None:
    ini = (
        "[s]\n"
        'a="hello world"\n'
        'b="a=b;c"\n'
        'c="line\\nnext"\n'
        'd="quote\\"inside"\n'
        'e="back\\\\slash"\n'
        'f="x;y";fora\n'
        'g=""\n'
    )

    doc = parse_bytes(make_file(ini))

    assert doc["s"]["a"] == "hello world"
    assert doc["s"]["b"] == "a=b;c"
    assert doc["s"]["c"] == "line\\nnext"
    assert doc["s"]["d"] == 'quote"inside'
    assert doc["s"]["e"] == "back\\slash"
    assert doc["s"]["f"] == "x;y"
    assert doc["s"]["g"] == ""


def test_valores_entre_aspas_simples() -> None:
    ini = (
        "[s]\n"
        "a='hello world'\n"
        "b='a=b;c'\n"
        "c='back\\slash'\n"
        "d=''; depois\n"
    )

    doc = parse_bytes(make_file(ini))

    assert doc["s"]["a"] == "hello world"
    assert doc["s"]["b"] == "a=b;c"
    assert doc["s"]["c"] == "back\\slash"
    assert doc["s"]["d"] == ""


@pytest.mark.parametrize(
    "word",
    ["true", "false", "yes", "no", "on", "off", "null", "none", "TRUE", "False", "NuLl"],
)
def test_palavra_reservada_sem_aspas_e_rejeitada(word: str) -> None:
    with pytest.raises(IniSyntaxError, match="palavra reservada"):
        parse_bytes(make_file(f"[s]\na={word}\n"))


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ('"true"', "true"),
        ('"false"', "false"),
        ('"null"', "null"),
        ('"yes"', "yes"),
        ('"no"', "no"),
        ('"none"', "none"),
        ("'on'", "on"),
    ],
)
def test_palavra_reservada_entre_aspas_e_texto_literal(raw: str, expected: str) -> None:
    doc = parse_bytes(make_file(f"[s]\na={raw}\n"))

    assert doc["s"]["a"] == expected


def test_aspas_com_valor_numerico_funciona_no_get_int() -> None:
    doc = parse_bytes(make_file('[s]\nn="60"\n'))

    assert doc["s"]["n"] == "60"
    assert doc.get_int("s", "n") == 60


@pytest.mark.parametrize(
    "line",
    [
        "a=b=c",
        "a=it's",
        'a=he said "hi"',
        'a="sem fechar',
        "a='sem fechar",
        'a="ok" lixo',
        "a='ok' lixo",
        "a=\"termina com barra\\",
    ],
)
def test_valores_invalidos(line: str) -> None:
    with pytest.raises(IniSyntaxError):
        parse_bytes(make_file(f"[s]\n{line}\n"))


def test_aspas_em_valor_sem_aspas_orienta_usar_aspas() -> None:
    with pytest.raises(IniSyntaxError, match="aspas"):
        parse_bytes(make_file('[s]\na=abc"def"\n'))


def test_igual_em_valor_sem_aspas_orienta_usar_aspas() -> None:
    with pytest.raises(IniSyntaxError, match="="):
        parse_bytes(make_file("[s]\na=b=c\n"))


def test_linha_sem_igual_ou_secao() -> None:
    with pytest.raises(IniSyntaxError, match="esperado 'chave=valor'"):
        parse_bytes(make_file("[s]\na=1\ngarbage\n"))


def test_chave_fora_de_secao() -> None:
    with pytest.raises(IniSyntaxError, match="fora de qualquer seção"):
        parse_bytes(make_file("chave=valor\n[s]\na=1\n"))


def test_chave_vazia() -> None:
    with pytest.raises(IniSyntaxError, match="chave vazia"):
        parse_bytes(make_file("[s]\n=valor\n"))


@pytest.mark.parametrize("line", ['"key"=1', "'key'=1", "a;b=1", "true=1", "NULL=1"])
def test_chaves_invalidas_ou_reservadas(line: str) -> None:
    with pytest.raises(IniSyntaxError):
        parse_bytes(make_file(f"[s]\n{line}\n"))


@pytest.mark.parametrize(
    ("header", "match"),
    [
        ("[sem_fechar", "sem ']'"),
        ("[]", "vazio"),
        ("[   ]", "vazio"),
        ("[a;b]", "inválido"),
        ("[a[b]", "inválido"),
        ("[s] lixo", "texto inesperado"),
    ],
)
def test_cabecalhos_de_secao_invalidos(header: str, match: str) -> None:
    with pytest.raises(IniSyntaxError, match=match):
        parse_bytes(make_file(f"{header}\na=1\n"))


def test_secoes_duplicadas_sao_mescladas() -> None:
    ini = "[s]\na=1\n[t]\nb=2\n[s]\nc=3\na=4\n"

    doc = parse_bytes(make_file(ini))

    assert doc.to_dict() == {"s": {"a": "4", "c": "3"}, "t": {"b": "2"}}


def test_chave_duplicada_ultima_vence() -> None:
    doc = parse_bytes(make_file("[s]\na=1\na=2\n"))

    assert doc["s"]["a"] == "2"


def test_texto_unicode() -> None:
    doc = parse_bytes(make_file("[s]\nsaudacao=olá, ação\n"))

    assert doc["s"]["saudacao"] == "olá, ação"


def test_cabecalho_invalido() -> None:
    raw = b"ZEROHEX.\n" + SAMPLE_INI.encode() + MAGIC

    with pytest.raises(InvalidMagicError) as exc_info:
        parse_bytes(raw)

    assert exc_info.value.location == "início"
    assert exc_info.value.actual == raw[: len(MAGIC)]


def test_rodape_invalido() -> None:
    raw = MAGIC + b"\n" + SAMPLE_INI.encode("utf-8") + b"ZEROHEX."

    with pytest.raises(InvalidMagicError) as exc_info:
        parse_bytes(raw)

    assert exc_info.value.location == "fim"
    assert exc_info.value.actual == raw[-len(MAGIC) :]


def test_somente_cabecalho_sem_rodape() -> None:
    with pytest.raises(InvalidMagicError) as exc_info:
        parse_bytes(MAGIC + b"\n" + SAMPLE_INI.encode("utf-8"))

    assert exc_info.value.location == "fim"


def test_arquivo_vazio_ou_so_com_um_marcador() -> None:
    with pytest.raises(InvalidMagicError):
        parse_bytes(b"")

    with pytest.raises(InvalidMagicError) as exc_info:
        parse_bytes(MAGIC)

    assert exc_info.value.location == "fim"


def test_corpo_utf8_invalido() -> None:
    raw = MAGIC + b"\n\xff\xfe" + MAGIC

    with pytest.raises(InvalidEncodingError):
        parse_bytes(raw)


def test_parse_file(tmp_path: Path) -> None:
    path = tmp_path / "config.zhex"
    path.write_bytes(make_file())

    doc = parse_file(path)

    assert doc.to_dict() == SAMPLE_SECTIONS


def test_parse_file_inexistente(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        parse_file(tmp_path / "nao_existe.zhex")


def test_interface_de_mapeamento() -> None:
    doc = parse_bytes(make_file("[s]\na=1\n"))

    assert "s" in doc
    assert "x" not in doc
    assert list(doc) == ["s"]
    assert len(doc) == 1
    assert doc["s"]["a"] == "1"
    with pytest.raises(KeyError):
        _ = doc["x"]


def test_get_com_default() -> None:
    doc = parse_bytes(make_file("[s]\na=1\n"))

    assert doc.get("s", "a") == "1"
    assert doc.get("s", "b") is None
    assert doc.get("s", "b", "padrao") == "padrao"
    assert doc.get("x", "a") is None
    assert doc.get("x", "a", "padrao") == "padrao"


def test_require() -> None:
    doc = parse_bytes(make_file("[s]\na=1\n"))

    assert doc.require("s", "a") == "1"

    with pytest.raises(MissingSectionError) as exc_info:
        doc.require("x", "a")
    assert exc_info.value.section == "x"

    with pytest.raises(MissingKeyError) as exc_info:
        doc.require("s", "b")
    assert exc_info.value.section == "s"
    assert exc_info.value.key == "b"


def test_get_int_valido() -> None:
    doc = parse_bytes(
        make_file(
            "[s]\na=60\nb=+5\nc=-2\nd= 7 \ne=0\n"
        )
    )

    assert doc.get_int("s", "a") == 60
    assert doc.get_int("s", "b") == 5
    assert doc.get_int("s", "d") == 7
    assert doc.get_int("s", "e", minimum=0) == 0
    assert doc.get_int("s", "c", minimum=None) == -2
    assert doc.get_int("s", "a", minimum=60, maximum=60) == 60


@pytest.mark.parametrize("bad", ["abc", "1.5", "1_0", "", "  ", "12a", "0x10"])
def test_get_int_invalido(bad: str) -> None:
    doc = parse_bytes(make_file(f'[s]\na="{bad}"\n'))

    with pytest.raises(InvalidValueError) as exc_info:
        doc.get_int("s", "a")

    assert exc_info.value.section == "s"
    assert exc_info.value.key == "a"


def test_get_int_negativo_rejeitado_por_padrao() -> None:
    doc = parse_bytes(make_file("[s]\na=-1\n"))

    with pytest.raises(InvalidValueError, match=">= 0"):
        doc.get_int("s", "a")


def test_get_int_minimo_e_maximo() -> None:
    doc = parse_bytes(make_file("[s]\na=5\n"))

    assert doc.get_int("s", "a", minimum=5) == 5
    assert doc.get_int("s", "a", maximum=5) == 5

    with pytest.raises(InvalidValueError, match=">= 6"):
        doc.get_int("s", "a", minimum=6)

    with pytest.raises(InvalidValueError, match="<= 4"):
        doc.get_int("s", "a", maximum=4)


def test_get_int_chave_ou_secao_ausente() -> None:
    doc = parse_bytes(make_file("[s]\na=1\n"))

    with pytest.raises(MissingSectionError):
        doc.get_int("x", "a")
    with pytest.raises(MissingKeyError):
        doc.get_int("s", "b")


def test_secoes_sao_imutaveis_e_to_dict_e_copia() -> None:
    doc = parse_bytes(make_file("[s]\na=1\n"))

    with pytest.raises(TypeError):
        doc.sections["s"] = {}  # type: ignore[index]
    with pytest.raises(TypeError):
        doc["s"]["a"] = "2"  # type: ignore[index]

    copy = doc.to_dict()
    copy["s"]["a"] = "mudou"
    assert doc["s"]["a"] == "1"


def test_construcao_direta_do_documento() -> None:
    from parse_zhex import ZhexDocument

    doc = ZhexDocument(sections={"s": {"a": "1"}})

    assert doc.to_dict() == {"s": {"a": "1"}}
