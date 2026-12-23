# 31 · Tool MCP com saída estruturada: o texto que vai pro modelo não passa pelo schema

Uma tool do SDK Python do MCP com retorno anotado (`-> SinaisVitais`) publica um `outputSchema` e devolve duas coisas: `structured_content`, validado pelo modelo Pydantic, e `content`, um bloco de texto. Esta demo mede, em 120 leituras sintéticas de sinais vitais com 11 tipos de defeito, o que sai em cada um quando a função devolve o `dict` do monitor e quando ela valida e devolve o objeto.

Resultado (22/12/2026, Linux, CPU, `mcp` 2.4.0): com a função devolvendo o `dict`, **o texto ficou diferente do `structured_content` em 20 das 40 respostas sem erro**. Em 10 delas, o texto levava dois campos que o schema não tem (`nome_paciente` e `obs_livre`, sintéticos), e o `structured_content` não. Nas outras 10, a FC ia como texto (`"98"`) no `content` e como número no `structured_content`. Validando e devolvendo o objeto, a diferença caiu pra **0 de 40**. Nas duas formas, 80 de 120 leituras viraram erro, com a mensagem genérica `Error executing tool <nome>`.

O código do próprio SDK diz que o modelo de linguagem lê só o `content` (comentário em `mcp/server/mcpserver/utilities/func_metadata.py`). Não testei nenhum host (Claude, Copilot, Cursor) pra confirmar o que cada um manda pro modelo.

*English: with the MCP Python SDK 2.4.0, a tool annotated `-> SinaisVitais` that returns a plain `dict` gets its `structured_content` validated and cleaned by Pydantic, but its text `content` is serialized from the raw dict. On 120 synthetic vital-sign readings, text and structured content disagreed in 20 of 40 successful calls; in 10, two fields outside the schema (a synthetic patient name and a free-text note) reached the text block only. Returning the validated model instance brought it to 0 of 40. Synthetic data, CPU only, no network, no API key.*

Artigo: https://rogerio.eti.br/mcp-saida-estruturada-texto-cru/

## Como rodar (3 comandos)

Testado em Python 3.13. Não usa modelo, rede (depois do pip) nem chave de API: o cliente conversa com o servidor no mesmo processo.

```bash
git clone https://github.com/rogeriorrodrigues/nursia-research-lab && cd nursia-research-lab/demos/31-mcp-saida-texto-cru
pip install -r requirements.txt
python3 gera_dados.py && python3 demo.py && python3 grafico.py && python3 -m pytest tests -q
```

## O que tem aqui

- `gera_dados.py`: 120 leituras sintéticas (semente 31), 10 de cada tipo: limpa, FC como texto, FC `96.0`, campo extra, FC `88.5`, FC `true`, FC `"88 bpm"`, temperatura com vírgula, temperatura em °F, SpO2 0, SpO2 nulo e SpO2 ausente. Grava `dados/leituras.jsonl`.
- `demo.py`: o modelo `SinaisVitais` (faixas de valor com `Field(ge=..., le=...)`), o servidor `MCPServer` com três tools de mesma assinatura (`devolve_dict`, `devolve_modelo` e `devolve_dict_sem_extra`, que devolve o `dict` mas com o modelo em `extra="forbid"`) e o cliente `mcp.Client` em processo, com `validate_tool_results=True` (o padrão). Para cada chamada, grava se deu erro, se o texto do `content` bate com o `structured_content` e se o campo extra chegou a cada um.
- `grafico.py`: desenha `results/fluxo.png` a partir de `results/resultado.json`.
- `tests/test_saida.py`: confere os dados sintéticos e roda de novo os casos de campo extra e SpO2 0.
- `results/`: `saida.txt` (tabela), `resultado.json`, `fluxo.png`, `pytest.txt`, `versoes.txt` e `capa.webp` (capa do artigo).

## Resultado (results/saida.txt)

| tipo | devolve_dict: erro / ok / texto ≠ estruturado / extra no texto | devolve_modelo: erro / ok / texto ≠ estruturado / extra no texto |
|---|---|---|
| limpa | 0 / 10 / 0 / 0 | 0 / 10 / 0 / 0 |
| fc_texto | 0 / 10 / 10 / 0 | 0 / 10 / 0 / 0 |
| fc_decimal_exato | 0 / 10 / 0 / 0 | 0 / 10 / 0 / 0 |
| campo_extra | 0 / 10 / 10 / 10 | 0 / 10 / 0 / 0 |
| os outros 8 tipos | 80 / 0 / 0 / 0 | 80 / 0 / 0 / 0 |

Exemplo com campo extra (`devolve_dict`):

```text
content={"leito":"L31","fc":110,"spo2":92,"temp":37.0,"nome_paciente":"Paciente Sintético 31","obs_livre":"familiar relata queda em casa ontem"}
structured_content={"leito": "L31", "fc": 110, "spo2": 92, "temp": 37.0}
```

Com `extra="forbid"` no modelo (`devolve_dict_sem_extra`), as 10 leituras com campo extra viraram erro (10 de 10), e o campo não chegou a lugar nenhum. A FC como texto continuou diferente entre texto e estruturado (10 de 30 respostas sem erro): o `forbid` trata campo a mais, não o valor cru.

A comparação "texto ≠ estruturado" é por valor JSON. No tipo `fc_decimal_exato`, o texto traz `96.0` e o estruturado `96`; como valor JSON é o mesmo número, conta como igual.

## Limites honestos

- Medi o SDK Python 2.4.0, servidor `MCPServer` (alto nível). O servidor de baixo nível e os SDKs de outras linguagens não entraram.
- Cliente e servidor no mesmo processo. Não testei stdio nem HTTP, nem um host real. O que cada host manda pro modelo (só `content`, só `structured_content` ou os dois) não foi medido aqui.
- Os 11 defeitos foram escolhidos por mim e são determinísticos: as 10 leituras de cada tipo dão sempre o mesmo resultado. A tabela mostra o comportamento por tipo, não uma taxa de erro de um monitor real.
- Os 80 erros são o comportamento esperado de um schema com faixas. O ponto aqui é outro: a mensagem que volta (`Error executing tool devolve_dict`) não diz qual campo falhou.
- Dado 100% sintético. "Paciente Sintético NN" é rótulo, não pessoa.

## Fonte

- SDK Python do MCP, `mcp` 2.4.0, licença MIT: https://github.com/modelcontextprotocol/python-sdk · documentação: https://py.sdk.modelcontextprotocol.io/
- Especificação MCP 2025-06-18, Tools, seção Structured Content e Output Schema: https://modelcontextprotocol.io/specification/2025-06-18/server/tools ("Servers MUST provide structured results that conform to this schema"; "a tool that returns structured content SHOULD also return the serialized JSON in a TextContent block").

Licença MIT (a do repositório). Demo do repositório de pesquisa do NursIA (PPGINFOS/UFSC, bolsa FAPESC).
