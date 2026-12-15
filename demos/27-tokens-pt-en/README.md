# 27 · Português custa mesmo mais token? PT-BR contra EN em três tokenizadores

Token é o pedaço de texto que o modelo lê e que a API cobra. Esta demo pega 6 textos de um simulador clínico de enfermagem (prompt de sistema, pergunta de aluno, duas notas de enfermagem, um recurso FHIR em JSON e uma consulta SQL), escritos em português e traduzidos para o inglês com o mesmo conteúdo, e conta os tokens dos dois lados em três tokenizadores: `cl100k_base` e `o200k_base` (tiktoken) e o do Qwen2.5 (aberto).

Resultado (14/12/2026, Linux, Python 3.13.18, `tiktoken` 0.14.0, `tokenizers` 0.23.3):

| grupo | cl100k_base | o200k_base | Qwen2.5 |
|---|---|---|---|
| texto livre (prosa + notas), PT/EN | 614/445 = **1,38x** | 514/437 = **1,18x** | 628/462 = **1,36x** |
| estruturado (JSON + SQL), PT/EN | 319/296 = 1,08x | 315/296 = 1,06x | 341/318 = 1,07x |
| tudo, PT/EN | 933/741 = 1,26x | 829/733 = 1,13x | 969/780 = 1,24x |

- Trocar `cl100k_base` por `o200k_base` cortou **11,1%** dos tokens em PT (933 → 829) e **1,1%** em EN (741 → 733).
- Tokens por caractere, em PT: prosa 0,294 / 0,240 / 0,291; notas 0,329 / 0,280 / 0,343; JSON 0,330 / 0,325 / 0,352; SQL 0,311 / 0,311 / 0,336 (cl100k / o200k / Qwen2.5).
- Exemplos curtos no `cl100k_base`: "São Paulo" 3 contra "New York" 2; "Engenharia de Dados" 6 contra "Data Engineering" 2; "saturação de oxigênio" 8 contra "oxygen saturation" 3.
- 1.000 notas de enfermagem como a do teste, por dia, só de entrada: 239.000 tokens em PT contra 174.000 em EN no `cl100k_base`; 201.000 contra 169.000 no `o200k_base`.

*English: On 6 parallel synthetic texts from a nursing education simulator, the Portuguese version took 1.38x the tokens of the English one for free text in `cl100k_base`, 1.18x in `o200k_base` and 1.36x in the Qwen2.5 tokenizer. For JSON and SQL the gap was 6 to 8%. Moving from `cl100k_base` to `o200k_base` cut 11.1% of the Portuguese tokens and 1.1% of the English ones.*

Artigo: https://rogerio.eti.br/portugues-custa-mais-token/

## Como rodar (3 comandos)

Python 3.11+. Clone o repositório e entre em `demos/27-tokens-pt-en`.

```bash
pip install -r requirements.txt
python3 demo.py && python3 gera_grafico.py   # gera results/saida.txt, resultado.json e o gráfico
python3 -m pytest tests -q -s                 # confere as afirmações do artigo
```

Na primeira execução, o `tiktoken` baixa os arquivos das codificações e o `demo.py` baixa o `tokenizer.json` do Qwen2.5 (cerca de 7 MB, revisão fixa `060db649`, guardado em `~/.cache/nursia-demo27`, fora do repositório). Depois disso roda sem rede, sem GPU e sem chave.

## O que tem aqui

- `textos.py`: os 6 pares PT/EN e 4 pares curtos. Tudo sintético, nomes fictícios ("Ana Teste", "João Exemplo"), sem número de CPF nem de CNS (o teste confere).
- `demo.py`: conta tokens, caracteres e palavras; soma por grupo; compara `cl100k_base` com `o200k_base`; mostra como cada termo é cortado.
- `gera_grafico.py`, `gera_capa.py`: as imagens de `results/`. A capa usa Inter e JetBrains Mono (OFL), que não estão no repositório.
- `results/`: `saida.txt`, `resultado.json`, `versoes.txt` (com o SHA-256 do `tokenizer.json`), `pytest.txt`, `grafico-tokens-pt-en.webp`, `capa.webp`.

## Limites

- Amostra pequena: 6 pares, 2.928 caracteres em PT. A razão depende da tradução: escrevi as duas versões, e outra tradução, mais curta ou mais longa, muda o número.
- Cada modelo tem o seu tokenizador. O `tiktoken` conta pelos modelos da OpenAI que usam essas codificações. Esta demo não conta pelo Claude nem pelo Gemini; pra eles, o caminho confiável é o endpoint de contagem do provedor, com conta e chave. O Qwen2.5 entra como exemplo de tokenizador aberto.
- Contagem de token não é conta de custo. O preço por milhão de tokens muda por modelo e por data, e a saída do modelo é cobrada à parte. Aqui só tem a entrada.
- Nada aqui mede qualidade de resposta. Prompt em inglês para tarefa em português pode gastar menos token e responder pior; não testei.

## Referências

- tiktoken (MIT): https://github.com/openai/tiktoken
- Qwen2.5 (Apache 2.0): https://huggingface.co/Qwen/Qwen2.5-0.5B, `tokenizer.json` na revisão `060db6499f32faf8b98477b0a26969ef7d8b9987`
- tokenizers (Apache 2.0): https://github.com/huggingface/tokenizers
- LOINC 59408-5 (usado no JSON e no SQL): https://loinc.org/59408-5

Licença MIT. Parte do repositório de pesquisa NursIA (PPGINFOS/UFSC, bolsa FAPESC). Como citar: Rodrigues, R. (2026). NursIA Research Lab, demo 27. https://github.com/rogeriorrodrigues/nursia-research-lab
