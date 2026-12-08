# 22 · Chunking de RAG e CPF: o redator roda antes ou depois do splitter?

Num pipeline de RAG, o texto é partido em pedaços (chunks) antes de virar embedding. Se o redator de dado pessoal roda **depois** do splitter, em cada chunk, ele só reconhece o CPF que ficou inteiro. CPF cortado na fronteira de dois chunks passa como dois números soltos e vai pro banco vetorial. Esta demo mede isso com o `langchain-text-splitters` 1.2.0 em 500 notas de enfermagem sintéticas, cada uma com um CPF, e compara com o redator rodando **antes** do splitter.

Resultado (07/12/2026, Linux, CPU): com o splitter de tamanho fixo (200 caracteres, sem sobreposição), **30 de 500** CPFs foram cortados. Depois do redator por chunk, os 30 deixaram pelo menos 8 dos 11 dígitos à vista, e **18** podiam ser remontados inteiros juntando dois chunks vizinhos. Com sobreposição de 40 caracteres, nenhum CPF ficou cortado em todos os chunks, mas **57** deixaram pedaço de 3 ou mais dígitos na ponta de um chunk (22 com 8 dígitos ou mais). Com o `TokenTextSplitter` (cl100k, 64 tokens), 33 cortados e 19 remontáveis; com sobreposição de 16 tokens, 61 com pedaço. O `RecursiveCharacterTextSplitter` não cortou nenhum CPF. Redigindo **antes** de partir: **0** em todas as 6 configurações.

*English: In a RAG pipeline, if the PII redactor runs per chunk after splitting, a CPF (Brazilian taxpayer number, synthetic and invalid by construction here) cut at a chunk boundary is missed. With langchain-text-splitters 1.2.0 on 500 synthetic nursing notes: a fixed 200-character splitter cut 30 of 500 CPFs; after per-chunk redaction all 30 still showed at least 8 of 11 digits and 18 could be rebuilt by joining two neighbouring chunks. A 40-character overlap left 57 CPFs with a 3+ digit fragment at a chunk edge. TokenTextSplitter (cl100k, 64 tokens): 33 cut, 19 rebuildable; with a 16-token overlap, 61 with a fragment. RecursiveCharacterTextSplitter cut none. Redacting before splitting: 0 in all 6 configurations.*

Artigo: https://rogerio.eti.br/chunking-rag-cpf-redator/

## Como rodar (3 comandos)

Python 3.11+. Clone o repositório e entre em `demos/22-chunking-rag-cpf`.

```bash
pip install -r requirements.txt
python3 gera_notas.py && python3 demo.py      # gera as 500 notas, mede as 6 configurações, grava results/
python3 -m pytest tests -q -s                 # prova a afirmação central sem rede, em menos de 1 s
```

CPU, sem GPU, sem chave de API, sem conta, sem modelo. Na primeira execução o tiktoken baixa o arquivo `cl100k_base` e confere o hash. Na máquina onde rodei, o endereço de download estava bloqueado; usei o mesmo arquivo que vem dentro do pacote `litellm` 1.112.1 (pasta `litellm_core_utils/tokenizers`), apontando `TIKTOKEN_CACHE_DIR` pra ele, como na [demo 21](../21-mcp-fhir-tool-enxuta/). O teste não depende disso: usa só os splitters de caractere.

## O que tem aqui

- `gera_notas.py`: 500 evoluções de enfermagem sintéticas, de 464 a 971 caracteres, semente fixa (22). Cada nota tem um CPF numa frase de identificação, em posição sorteada: 250 formatados (`123.456.789-09`) e 250 só com dígitos.
- `demo.py`: 6 configurações de splitter. Pra cada uma, parte as notas e roda o mesmo redator de duas formas: depois de partir (em cada chunk) e antes de partir (na nota inteira). Conta CPFs cortados, CPFs com pedaço à vista e CPFs remontáveis.
- `tests/test_chunking.py`: confere que o CPF é inválido, que o redator pega os dois formatos e que, no splitter de tamanho fixo, redigir depois vaza e redigir antes não.
- `results/`: `saida.txt` (a tabela), `resultado.json` (tudo, com um exemplo por configuração), `versoes.txt`, `pytest.txt` e `saida_ponta_simples.txt` (a primeira contagem, com o erro descrito no artigo: `python3 demo.py --ponta-simples`).

O redator é uma regex comum de CPF, e a correção é só a ordem:

```python
RE_CPF = re.compile(r"(?<!\d)\d{3}\.?\d{3}\.?\d{3}-?\d{2}(?!\d)")

def redige(texto):
    return RE_CPF.sub("[CPF]", texto)

# vaza: chunks = [redige(c) for c in splitter.split_text(texto)]
# não vaza: chunks = splitter.split_text(redige(texto))
```

## Resultado (results/saida.txt)

| splitter | chunks | CPFs cortados | redige depois: com pedaço | 8+ dígitos | remontáveis | redige antes |
|---|---:|---:|---:|---:|---:|---:|
| tamanho fixo 200 car., sem sobreposição | 2.060 | 30 | 30 | 30 | 18 | 0 |
| tamanho fixo 200 car., sobreposição 40 | 2.371 | 0 | 57 | 22 | 0 | 0 |
| recursivo 200 car., sobreposição 40 | 2.763 | 0 | 0 | 0 | 0 | 0 |
| recursivo 500 car., sobreposição 50 | 1.411 | 0 | 0 | 0 | 0 | 0 |
| token cl100k 64, sem sobreposição | 2.011 | 33 | 33 | 33 | 19 | 0 |
| token cl100k 64, sobreposição 16 | 2.425 | 0 | 61 | 29 | 0 | 0 |

- **cortados**: o CPF não ficou inteiro em nenhum chunk.
- **com pedaço**: sobrou, depois do redator, uma sequência de 3 ou mais dígitos do CPF encostada na ponta de um chunk.
- **8+ dígitos**: somando os pedaços, 8 ou mais dos 11 dígitos estão à vista. Faltam no máximo 3: são até 1.000 candidatos.
- **remontáveis**: os 11 dígitos aparecem somando os pedaços.

Com sobreposição, o CPF aparece inteiro no chunk seguinte e o redator pega ali. O pedaço que ficou no fim do chunk anterior, não. Por isso a sobreposição zerou os cortados e aumentou os pedaços (57 contra 30 no tamanho fixo). A medição toda levou 0,90 s.

Exemplo do token splitter sem sobreposição (`nota-030`, o CPF inteiro somando os dois chunks):

```text
chunk termina: ...' Solicitada autorizacao do convenio para Luiz Sintetico, documento 784'
chunk começa:  '79966690. Acesso venoso periferico em membro superior esquerdo, sem si'...
```

## Limites honestos

- **O recursivo só se salvou porque o CPF não tem espaço.** Os separadores padrão são `["\n\n", "\n", " ", ""]`: ele parte em espaço e nunca dentro de uma palavra menor que o chunk. CPF escrito com espaço (`123 456 789 09`), quebrado em linha ou colado em OCR ruim não foi medido.
- **O redator é uma regex.** Não confere dígito verificador, então pega os CPFs sintéticos inválidos. Redator que valida DV ou que usa modelo (Presidio, NER) tem outros furos; aqui o ponto é só a ordem.
- **Pedaço de 1 ou 2 dígitos não conta.** Por isso "cortados" (30) e "remontáveis" (18) diferem no tamanho fixo: nos outros 12, um dos lados ficou com menos de 3 dígitos.
- **Só CPF.** CNS, telefone, nome e endereço não foram medidos. Nome nem é número: a regex não pegaria de jeito nenhum.
- **Tamanho de chunk pequeno.** 200 caracteres e 64 tokens aumentam o número de fronteiras. Com chunk maior, menos CPFs caem na fronteira, mas a chance não vai a zero.
- Todo dado é sintético: nome com sobrenome "Sintetico", CPF com o 2º dígito verificador trocado de propósito (inválido por construção).

## Fonte

- `langchain-text-splitters` 1.2.0, licença MIT, repositório https://github.com/langchain-ai/langchain (pasta `libs/text-splitters`). Separadores padrão do `RecursiveCharacterTextSplitter` lidos no código do pacote instalado.
- tiktoken 0.14.0, licença MIT: https://github.com/openai/tiktoken
- Versões desta execução: `results/versoes.txt`.

NursIA é pesquisa do PPGINFOS/UFSC, com bolsa FAPESC. Licença MIT, como o resto do repositório.
