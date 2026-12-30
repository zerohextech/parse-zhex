from __future__ import annotations

import json
from pathlib import Path

import pytest

from parse_zhex import MAGIC, __version__
from parse_zhex.cli import main

SAMPLE = (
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
)


def write_sample(path: Path) -> Path:
    path.write_bytes(MAGIC + b"\n" + SAMPLE.encode("utf-8") + MAGIC)
    return path


def test_cli_saida_texto(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    path = write_sample(tmp_path / "config.zhex")

    assert main([str(path)]) == 0
    out = capsys.readouterr().out
    assert "Formato: ZEROHEX" in out
    assert "Seções: 4" in out
    assert "[whats]" in out
    assert "  name = ZERO-HEX-4722" in out
    assert "  codename = {237F0002-99CA-4458-AB1A-F7966B29135C}" in out
    assert "  zerohex = " in out


def test_cli_secoes_livres(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    path = tmp_path / "custom.zhex"
    path.write_bytes(MAGIC + b"\n[minha]\nchave=valor\n" + MAGIC)

    assert main([str(path)]) == 0
    out = capsys.readouterr().out
    assert "Seções: 1" in out
    assert "[minha]" in out
    assert "  chave = valor" in out


def test_cli_saida_json(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    path = write_sample(tmp_path / "config.zhex")

    assert main([str(path), "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["whats"]["name"] == "ZERO-HEX-4722"
    assert data["limites"]["respostas_por_hora"] == "4"
    assert data["auth"]["zerohex"] == ""


def test_cli_arquivo_invalido(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    path = tmp_path / "invalido.zhex"
    path.write_bytes(b"nao e zhex")

    assert main([str(path)]) == 1
    assert "assinatura mágica inválida" in capsys.readouterr().err


def test_cli_ini_invalido(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    path = tmp_path / "invalido.zhex"
    path.write_bytes(MAGIC + b"\n[s]\na=yes\n" + MAGIC)

    assert main([str(path)]) == 1
    assert "palavra reservada" in capsys.readouterr().err


def test_cli_arquivo_inexistente(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main([str(tmp_path / "sumiu.zhex")]) == 1
    assert "erro ao abrir arquivo" in capsys.readouterr().err


def test_cli_version(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exc_info:
        main(["--version"])

    assert exc_info.value.code == 0
    assert __version__ in capsys.readouterr().out
