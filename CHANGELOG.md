# Changelog

O formato segue [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/) e o
projeto usa [Versionamento Semântico](https://semver.org/lang/pt-BR/).

## [Unreleased]

## [0.1.0] - 2026-12-23

### Added

- Estrutura inicial do pacote `parse-zhex` para publicação no PyPI.
- Parser (`parse_bytes`, `parse_file`) para o formato ZEROHEX (`.zhex`):
  marcador `0x5A45524F4845582E` no início/fim e corpo INI UTF-8 compatível com
  `parse_ini_string` do PHP.
- `ZhexDocument` com seções e chaves arbitrárias (sem nomes obrigatórios),
  valores string preservando maiúsculas/minúsculas.
- Validação/conversão de inteiros via `ZhexDocument.get_int(minimum=0, maximum=None)`.
- Suporte a valores entre aspas simples/duplas, escapes do PHP, comentários `;`
  e `#`, seções duplicadas mescladas e chaves duplicadas (última vence).
- Exceções específicas (`InvalidMagicError`, `InvalidEncodingError`,
  `IniSyntaxError`, `MissingSectionError`, `MissingKeyError`,
  `InvalidValueError`).
- Testes de paridade com `parse_ini_string` do PHP (`tests/test_php_compat.py`).
- CLI `zhex` com saída em texto e JSON.
- Suíte de testes, lint (`ruff`), tipagem (`mypy`) e workflows de CI/publicação.
