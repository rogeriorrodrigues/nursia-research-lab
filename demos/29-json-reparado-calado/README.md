# 29 · JSON quebrado de LLM: o conserto que passa calado

Quando o modelo devolve JSON quebrado, a saída fácil é consertar com o `json_repair` e seguir. Esta demo mede o preço disso numa ficha de sinais vitais sintética: 200 respostas de modelo simuladas, 20 sem defeito e 180 com um de 9 defeitos comuns (cerca de markdown, texto em volta, vírgula sobrando, aspas simples, comentário, corte por limite de tokens, decimal com vírgula, `True` do Python, `97%` no número). Cada resposta passa por cinco caminhos até virar uma ficha validada pelo Pydantic, e o resultado é comparado com o registro original.

Resultado (20/12/2026, Linux, CPU): o `json_repair` 0.64.10 levou de 20 para **160 de 200** fichas certas. Mas **9 de 200 passaram com a observação de enfermagem cortada no meio**, sem erro nenhum: eram respostas truncadas por limite de tokens, e o reparo fechou a string e a chave. O `strict=True` da biblioteca não pegou esses 9. Uma checagem simples antes do reparo (sem `}` no texto, a resposta foi cortada e volta pro modelo) manteve as 160 certas e zerou os erros calados.

*English: json_repair 0.64.10 turned 20 of 200 valid records (plain `json.loads`) into 160 of 200 on synthetic LLM outputs for a nursing vital-signs form. But 9 of 200 truncated outputs (max-token cut-offs) were silently "repaired" into valid records with the free-text note cut mid-word, and `strict=True` did not catch them. A simple guard (no closing brace means the output was cut, ask again) kept 160 correct records and 0 silent errors. Synthetic data, CPU only, no API key.*

Artigo: https://rogerio.eti.br/json-quebrado-llm-json-repair/

## Como rodar (3 comandos)

Testado em Python 3.13. Não usa modelo, rede (depois do pip) nem chave de API.

```bash
git clone https://github.com/rogeriorrodrigues/nursia-research-lab && cd nursia-research-lab/demos/29-json-reparado-calado
pip install -r requirements.txt
python3 gera_saidas.py && python3 demo.py && python3 -m pytest tests -q   # 200 respostas, 5 caminhos; grava results/
```

## O que tem aqui

- `gera_saidas.py`: 200 registros sintéticos (`paciente_id` SINT-0001 a SINT-0200, valores sorteados com semente 29) e, para cada um, uma "resposta de modelo" com um defeito aplicado. Grava `dados/saidas.jsonl` com o texto e o gabarito.
- `demo.py`: a ficha em Pydantic (`extra="forbid"`, faixas de valor), os cinco caminhos e a contagem de três estados por resposta: **certo** (igual ao original), **recusado** (erro visível, vai pra nova tentativa) e **errado calado** (passou na validação, mas difere do original).
- `tests/test_reparo.py`: confere os dados, mostra um corte que o reparo aceita e o freio recusa, e confere os números da tabela.
- `results/`: `saida.txt` (tabelas por caminho e por defeito), `resultado.json`, `estados.png` (gráfico), `versoes.txt`, `pytest.txt`, `capa.webp`.

Os cinco caminhos:

| caminho | o que faz |
|---|---|
| estrito | `json.loads` puro |
| envelope | tira o que está antes do 1º `{` e depois do último `}`, depois `json.loads` |
| reparo | `json_repair.loads` |
| strict | `json_repair.loads(..., strict=True)` |
| freio | igual ao envelope, mas repara o trecho com `json_repair`; sem `}` no texto, recusa |

O freio inteiro:

```python
def freio(t: str):
    ini, fim = t.find("{"), t.rfind("}")
    if ini < 0 or fim < ini:
        raise ValueError("resposta não fecha a chave: provável corte por limite de tokens")
    return json_repair.loads(t[ini:fim + 1])
```

## Resultado (results/saida.txt)

| caminho | certo | recusado | errado calado |
|---|---:|---:|---:|
| estrito (`json.loads`) | 20 | 180 | 0 |
| envelope + `json.loads` | 60 | 140 | 0 |
| `json_repair` | 160 | 31 | **9** |
| `json_repair` `strict=True` | 120 | 71 | **9** |
| freio + `json_repair` | 160 | 40 | 0 |

Por defeito, no `json_repair` padrão (20 respostas em cada):

| defeito | certo | recusado | errado calado |
|---|---:|---:|---:|
| controle (JSON válido) | 20 | 0 | 0 |
| cerca de markdown | 20 | 0 | 0 |
| texto em volta | 20 | 0 | 0 |
| vírgula sobrando | 20 | 0 | 0 |
| aspas simples | 20 | 0 | 0 |
| comentário `//` | 20 | 0 | 0 |
| corte por limite de tokens | 0 | 11 | 9 |
| decimal com vírgula (`37,8`) | 0 | 20 | 0 |
| `True`/`False` do Python | 20 | 0 | 0 |
| unidade no número (`97%`) | 20 | 0 | 0 |

- Os 9 erros calados são todos no campo `observacao`, o último da ficha. Exemplo (id 124): o original era "Refere tontura ao levantar, orientado a chamar a enfermagem."; a ficha validada ficou com "Refere tontura ao levantar, orientado a chamar a enfe".
- Os outros 11 cortes pararam antes da observação. Aí faltavam campos obrigatórios e o Pydantic recusou: o erro apareceu.
- No decimal com vírgula, o `json_repair` virou `37,8` no texto `"37,8"`, e o Pydantic recusou porque `temperatura` é `float`. Com o campo tipado como `str`, isso passaria.
- O `strict=True` recusou a cerca de markdown e o texto em volta (por isso caiu pra 120 certas), mas aceitou o corte do mesmo jeito.
- Tempo: abaixo de 0,1 ms por resposta em todos os caminhos.

## Limites honestos

- **Os defeitos são sintéticos e escritos por mim.** Não vieram de um modelo de verdade. A proporção (20 de cada) não é a frequência real de nenhum modelo; serve pra ver o que cada caminho faz com cada defeito.
- **O freio é simples de propósito, e o 0 dele é garantido pela construção do teste.** A ficha é plana, então nenhum corte deixa `}` antes do fim; e a regra foi ajustada depois de ver os dados (a 1ª versão exigia o texto terminar em `}` e recusava as 20 com texto em volta). Ele só olha se existe `}` no texto. Numa ficha com objeto aninhado, um corte depois do 1º `}` interno passaria. Na API, o sinal certo de corte é o motivo de parada da resposta (`finish_reason` igual a `length` na OpenAI, `stop_reason` igual a `max_tokens` na Anthropic); use os dois.
- **A ordem dos campos decide quem sofre.** Aqui o texto livre era o último campo. Se fosse um número, o corte poderia deixar `"dor": 1` no lugar de `"dor": 10`, passando na faixa de 0 a 10. Não medi esse caso.
- **Não testei o modo com schema** (`schema=` do `json_repair`, marcado como beta no README da biblioteca) nem saída estruturada nativa da API, que reduz a chance do JSON quebrar na origem.
- **Falso alarme do freio não medido.** Quando só falta o `}` final, ele recusa uma resposta que o reparo consertaria certo. Nenhum corte da demo caiu nesse ponto.
- **Uma execução, determinística.** Semente fixa; rodar de novo dá o mesmo número (conferido num venv limpo).

## Fonte

- `json_repair` 0.64.10, licença MIT, PyPI 01/12/2026: https://pypi.org/project/json-repair/0.64.10/ · repositório https://github.com/mangiucugna/json_repair. O README diz que a biblioteca conserta "truncated values" e descreve o `strict=True` ("Strict mode is not a general-purpose JSON validator").
- Pydantic 2.14.4: https://pydantic.dev/docs/validation/latest/concepts/models/
- RFC 8259, o formato JSON: https://www.rfc-editor.org/rfc/rfc8259
- Motivo de parada da resposta: https://developers.openai.com/api/reference/resources/chat (`finish_reason`) e https://platform.claude.com/docs/en/api/messages (`stop_reason`).
- Versões desta execução: `results/versoes.txt`.

NursIA é pesquisa do PPGINFOS/UFSC, com bolsa FAPESC. Licença MIT, como o resto do repositório.
