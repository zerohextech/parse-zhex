# parse-zhex

Biblioteca Python para fazer o parse de arquivos `.zhex` (formato ZEROHEX), com CLI incluída.

Esta lib pode ser usada por qualquer pessoa, entidade, empresa, comunidade de software, profissionais de forense e demais públicos. Não se trata de uma exclusividade, mas carrega nossa identidade no código.

O uso é simples, interpretado como arquivos "ini" geralmente presentes na maioria dos Sistemas Operacionais e Servidores Web.

Para saber mais sobre nosso trabalho, visite nosso site: https://zerohex.com.br

## Formato do arquivo

O arquivo é texto UTF-8 delimitado pelo marcador ASCII literal
`0x5A45524F4845582E` (18 bytes) no início e no fim, com um corpo INI entre eles:

```ini
0x5A45524F4845582E
[auth]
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
0x5A45524F4845582E
```

## Regras do parser

- O arquivo deve começar pelo marcador (sem espaços/BOM antes).
- O arquivo deve terminar pelo marcador; espaços em branco/quebras de linha
  depois do marcador final são tolerados.
- O corpo entre os marcadores é um INI UTF-8 **compatível com o
  `parse_ini_string($corpo, true)` do PHP** (veja a seção
  [Configurações e compatibilidade com PHP](#configurações-e-compatibilidade-com-php)).
- **Não há seções nem chaves obrigatórias.** Os nomes de seção e de chave são
  livres, definidos pelo usuário, e maiúsculas/minúsculas são preservadas.
- Os valores são sempre strings (como no modo padrão do `parse_ini` do PHP).
- Para ler e validar inteiros, use `doc.get_int(...)` (veja abaixo).
- Toda chave precisa estar dentro de uma seção.

## Estrutura do projeto

```text
parse-file-zhex/
├── .github/
│   └── workflows/
│       ├── ci.yml              # lint, mypy, testes em matriz + build/twine check
│       └── publish.yml         # publica no PyPI via Trusted Publishing
├── src/
│   └── parse_zhex/
│       ├── __init__.py         # API pública e __version__
│       ├── __main__.py         # python -m parse_zhex
│       ├── cli.py              # comando `zhex`
│       ├── exceptions.py       # exceções do formato
│       ├── models.py           # ZhexDocument (seções arbitrárias + get_int)
│       ├── parser.py           # parse_bytes / parse_file + INI compatível com PHP
│       └── py.typed            # marca o pacote como tipado (PEP 561)
├── tests/
│   ├── test_cli.py
│   ├── test_parser.py
│   └── test_php_compat.py      # paridade com o PHP (roda se `php` estiver no PATH)
├── .gitignore
├── CHANGELOG.md
├── LICENSE                     # MIT
├── pyproject.toml              # metadados, build (hatchling) e ferramentas
└── README.md
```

## Requisitos

- Python 3.10+

## Desenvolvimento

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
source .venv/bin/activate

python -m pip install -e ".[dev]"
pytest
ruff check .
mypy
```

## Uso

### API

```python
from parse_zhex import parse_file, parse_bytes

doc = parse_file("config.zhex")

# Acesso tipo mapeamento: doc[seção][chave], sempre string
print(doc["whats"]["name"])                  # ZERO-HEX-4722
print(doc["auth"]["zerohex"])                # ""
print(doc.get("whats", "name", "padrão"))    # valor ou default
print(doc.require("tempos", "espera_min"))   # "60" (ou MissingSectionError/MissingKeyError)

# Inteiros: converte e valida (decimal, sem 1_0/1.5, >= 0 por padrão)
espera = doc.get_int("tempos", "espera_min")
limite = doc.get_int("limites", "respostas_por_hora", minimum=0, maximum=100)
print(espera, limite)                        # 60 4

# Também disponível: doc.get_int("s", "k", minimum=None) aceita negativos

print(doc.to_dict())                         # {"auth": {...}, "whats": {...}, ...}
print(doc["minha_secao"])                    # qualquer seção definida pelo usuário
print(len(doc), list(doc))                   # quantidade e nomes das seções
```

`doc.sections` (e cada seção) é somente leitura (`MappingProxyType`); `to_dict()`
retorna uma cópia mutável pronta para JSON.

### Validação de inteiros

`doc.get_int(section, key, *, minimum=0, maximum=None)` usa as regras:

- texto decimal opcionalmente precedido de `+`/`-` (rejeita `1.5`, `1_0`,
  vazio, hexadecimal etc.);
- `minimum` padrão `0` (passe `minimum=None` para permitir negativos);
- `maximum` opcional;
- erros lançam `InvalidValueError` com seção, chave, valor e motivo.

### Tratamento de erros

Todas as exceções herdam de `ZhexError`; erros de formato herdam de `ZhexFormatError`:

| Exceção                | Quando ocorre                                                   |
| ---------------------- | --------------------------------------------------------------- |
| `InvalidMagicError`    | marcador inicial ou final ausente/incorreto                     |
| `InvalidEncodingError` | corpo não é UTF-8 válido                                        |
| `IniSyntaxError`       | INI inválido ou fora do subconjunto compatível com o PHP        |
| `MissingSectionError`  | `require()`/`get_int()` em seção inexistente                    |
| `MissingKeyError`      | `require()`/`get_int()` em chave inexistente                    |
| `InvalidValueError`    | `get_int()` em valor não inteiro ou fora de `minimum`/`maximum` |

### CLI

```bash
zhex config.zhex
zhex config.zhex --json
python -m parse_zhex config.zhex
```

Saída de texto:

```text
Arquivo: config.zhex
Formato: ZEROHEX
Seções: 4
[auth]
  codename = {237F0002-99CA-4458-AB1A-F7966B29135C}
  zerohex = 
[whats]
  name = ZERO-HEX-4722
...
```

Códigos de saída: `0` sucesso, `1` arquivo inválido ou erro de leitura/abertura.

## Configurações e compatibilidade com PHP

O corpo INI foi feito para funcionar também com `parse_ini_string($corpo, true)`
(ou `parse_ini_file` após remover os marcadores), no modo padrão que devolve
strings. Para arquivos aceitos pelo parser, o resultado é idêntico ao do PHP
(`tests/test_php_compat.py` compara os dois quando `php` está no PATH):

```php
<?php
const ZHEX_MARKER = '0x5A45524F4845582E';

$raw = trim(file_get_contents('config.zhex'));
if (!str_starts_with($raw, ZHEX_MARKER) || !str_ends_with($raw, ZHEX_MARKER)) {
    throw new RuntimeException('Arquivo .zhex inválido');
}
$corpo = trim(substr($raw, strlen(ZHEX_MARKER), -strlen(ZHEX_MARKER)));

$config = parse_ini_string($corpo, true); // seções => arrays de strings
// $config['whats']['name'] === 'ZERO-HEX-4722'
```

### Regras para manter a compatibilidade

- Seções: `[nome]` — nome livre, preservado exatamente como escrito (inclusive
  maiúsculas/minúsculas e espaços internos). Nada de `;`, `[` ou `]` no nome.
- Chaves: texto antes do primeiro `=` (espaços nas pontas são removidos),
  preservando maiúsculas/minúsculas. Não use aspas, `;` nem palavras reservadas
  do PHP como chave.
- Comentários: linhas iniciadas por `;` ou `#` são ignoradas. `;` no fim de uma
  linha (fora de aspas) inicia comentário, inclusive depois de `]` ou de um
  valor entre aspas. `#` no meio da linha **não** é comentário (faz parte do
  valor), igual ao PHP.
- Valores entre aspas:
  - `"..."`: aceita `;`, `=`, `#` e espaços; `\"` vira `"`, `\\` vira `\`;
    outros escapes como `\n` ficam literais (barra + letra), igual ao PHP.
  - `'...'`: literal, sem processar escapes; backslash é caractere comum.
- Valores sem aspas: não podem conter `=` nem aspas (`"`/`'`) — nesse caso
  coloque o valor inteiro entre aspas.
- Palavras reservadas do PHP (`true`, `false`, `yes`, `no`, `on`, `off`,
  `null`, `none`, sem diferenciar maiúsculas) **precisam de aspas**. Sem aspas o
  PHP converteria para `"1"`/`""`; o parser rejeita para garantir que o valor
  lido seja idêntico nos dois parsers.
- Chaves duplicadas: a última vence. Seções duplicadas são mescladas (igual ao
  PHP).
- O parser é mais estrito que o PHP em casos malformados: rejeita linhas sem
  `=`/seção, chaves fora de seção (o PHP aceita chaves globais), texto extra
  depois de aspas fechadas e cabeçalhos inválidos.
- Recomendado usar UTF-8 sem BOM e sem caracteres de controle.

## Apoiado e mantido por

<p align="center">
  <img src="https://raw.githubusercontent.com/zerohextech/parse-zhex/main/resources/assets_staticAAAAAAq=d1_0x_zerohex_brc_allfd_0xAF110A.png" alt="ZERO HEX - Sistemas e Forense" width="150" height="91">
</p>

<p>
  <strong>Zero Hex - Sistemas e Forense</strong><br>
  Acesse: <a href="https://zerohex.com.br" title="Sistemas online personalizados">https://zerohex.com.br</a><br>
  Fale conosco em: contato[at]zerohex.com.br
</p>

## Licença

[MIT](https://choosealicense.com/licenses/mit/)
