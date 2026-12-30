"""Testes de paridade com ``parse_ini_string`` do PHP.

Executados apenas quando o binário ``php`` está disponível no PATH.
"""

from __future__ import annotations

import json
import shutil
import subprocess

import pytest

from parse_zhex import MAGIC, parse_bytes

PHP = shutil.which("php")
pytestmark = pytest.mark.skipif(PHP is None, reason="PHP CLI não disponível no PATH")

PHP_SCRIPT = (
    "$ini = stream_get_contents(STDIN);"
    "$r = @parse_ini_string($ini, true);"
    "if ($r === false) { fwrite(STDERR, 'parse_ini_string falhou'); exit(1); }"
    "echo json_encode($r, JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE);"
)

CASES: dict[str, str] = {
    "secoes_livres": "[qualquer]\nchave=valor\n[outra]\nx=1\n",
    "exemplo_completo": (
        "[auth]\n"
        "codename={237F0002-99CA-4458-AB1A-F7966B29135C}\n"
        "zerohex=\n"
        "\n"
        "[whats]\n"
        "name=ZERO-HEX-4722\n"
        "\n"
        "[tempos]\n"
        "espera_min=60\n"
        "espera_max=180\n"
        "intervalo_contato_min=120\n"
        "intervalo_contato_max=300\n"
        "\n"
        "[limites]\n"
        "respostas_por_hora=4\n"
    ),
    "aspas_duplas_e_escapes": (
        '[s]\n'
        'a="hello world"\n'
        'b="a=b;c"\n'
        'c="line\\nnext"\n'
        'd="quote\\"inside"\n'
        'e="back\\\\slash"\n'
        'f=""\n'
    ),
    "aspas_simples": "[s]\na='hello world'\nb='a=b;c'\nc='back\\slash'\nd=''\n",
    "comentarios": (
        "; linha\n"
        "# linha\n"
        "[s] ; secao\n"
        "a=hello ; comentario\n"
        "b=60;sem espaco\n"
        "c=hello # inline faz parte do valor\n"
        "d=;vazio\n"
    ),
    "espacos_e_maiusculas": (
        "[Minha Secao]\n"
        "  Chave  =  valor com espaco  \n"
        "OutraChave=Valor\n"
    ),
    "duplicados": "[s]\na=1\na=2\n[t]\nb=1\n[s]\na=3\nc=4\n",
    "especiais": "[s]\na=ZERO-HEX-4722\nb={GUID}\nc=foo@bar.com\nd=C:\\path\\to\ne=[1,2]\n",
    "unicode": "[s]\nsaudacao=olá, ação\n",
    "vazio": "[s]\na=\n",
    "numeros_como_string": "[s]\na=0\nb=007\nc=+5\n",
}


def php_parse(ini: str) -> dict[str, dict[str, str]]:
    assert PHP is not None
    proc = subprocess.run(
        [PHP, "-r", PHP_SCRIPT],
        input=ini.encode("utf-8"),
        capture_output=True,
        check=True,
        timeout=15,
    )
    data = json.loads(proc.stdout.decode("utf-8"))
    if data == []:
        return {}
    return data  # type: ignore[no-any-return]


@pytest.mark.parametrize("name", list(CASES))
def test_resultado_identico_ao_php(name: str) -> None:
    ini = CASES[name]

    doc = parse_bytes(MAGIC + b"\n" + ini.encode("utf-8") + MAGIC)

    assert doc.to_dict() == php_parse(ini)
