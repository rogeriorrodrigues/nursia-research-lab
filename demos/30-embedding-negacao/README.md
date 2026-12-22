# 30 · O embedding enxerga o "não"? Negação e ordem em notas de enfermagem

Embedding é o vetor que representa o sentido de um texto; a busca do RAG compara esses vetores pela similaridade do cosseno (1 é igual, 0 é sem relação). A regra que se ensina é: frase parecida fica perto, frase diferente fica longe, e um corte de 0,85 separa o que entra no prompt. Esta demo testa isso com frases de enfermagem em português onde o sentido muda com uma palavra: "Paciente **refere** dor torácica" contra "Paciente **nega** dor torácica". E com frases que têm as mesmas palavras em outra ordem: "Hipertensão presente, diabetes ausente" contra "Diabetes presente, hipertensão ausente".

Resultado (21/12/2026, Linux, CPU), 30 achados e 15 pares invertidos, três modelos:

- A negação ficou **mais perto** da frase original que a paráfrase (mesmo sentido, outras palavras) em **27 de 30** achados no `blink-multilingual-64M` (estático), **20 de 30** no `paraphrase-multilingual-MiniLM-L12-v2` e **27 de 30** no `multilingual-e5-small`.
- Numa busca com as 30 paráfrases e as 30 negações no índice, usando a afirmação como pergunta, o 1º lugar foi a **negação do próprio achado** em 27, 14 e 27 de 30.
- As frases invertidas passaram de 0,85 em **15 de 15** nos três modelos (médias 0,999, 0,975 e 0,996).
- O corte de 0,85 não vale entre modelos: no e5-small, **17 de 30** pares de achados sem relação passaram de 0,85; no MiniLM, nenhum passou e só 1 de 30 paráfrases chegou lá.

*English: Do sentence embeddings see "not"? On 30 synthetic Brazilian Portuguese nursing findings, the negated sentence ("patient denies chest pain") was closer to the original than a same-meaning paraphrase in 27/30 (static blink-multilingual-64M), 20/30 (paraphrase-multilingual-MiniLM-L12-v2) and 27/30 (multilingual-e5-small). In a 60-sentence index, the top hit for the original was its own negation in 27, 14 and 27 of 30. Swapped-role sentences (same words, other order) scored above 0.85 in 15/15 for all models. A fixed 0.85 cutoff does not transfer: with e5-small, 17/30 unrelated pairs scored above it. CPU only, no API key.*

Artigo: https://rogerio.eti.br/embedding-negacao-cosseno/

## Como rodar (3 comandos)

Testado com Python 3.13.18. O teste não precisa de rede nem de modelo.

```bash
git clone https://github.com/rogeriorrodrigues/nursia-research-lab && cd nursia-research-lab/demos/30-embedding-negacao
pip install --index-url https://download.pytorch.org/whl/cpu torch==2.16.0 && pip install -r requirements.txt
python3 gera_dados.py && python3 demo.py && python3 -m pytest tests -q   # grava results/
```

CPU, sem GPU, sem chave de API, sem conta. Na primeira execução o `demo.py` baixa os três modelos do Hugging Face (1,2 GB no cache, medido nesta máquina; ver `results/cache.txt`). Sem `HF_TOKEN`, o download é anônimo e pode ficar lento.

## O que tem aqui

- `gera_dados.py`: 30 achados de enfermagem escritos à mão, cada um em três frases (afirmação, paráfrase com outras palavras, negação), e 15 pares com as mesmas palavras em outra ordem que troca quem tem o quê. Grava `dados/achados.jsonl` e `dados/inversoes.jsonl`. Nenhum dado de paciente real.
- `demo.py`: codifica tudo nos três modelos, normaliza os vetores e mede o cosseno de cada par; conta quantas negações passam de 0,85, em quantos achados a negação fica mais perto que a paráfrase e o que a busca devolve em 1º lugar.
- `tests/test_dados_e_cosseno.py`: confere os dados, a conta do cosseno e o resultado gravado.
- `results/`: `saida.txt` (tabela e cosseno de cada par), `resultado.json` (tudo), `pares.png` (gráfico), `versoes.txt`, `pytest.txt`, `cache.txt` (tamanho do cache dos modelos), `capa.webp` (capa do artigo).

O núcleo:

```python
from sentence_transformers import SentenceTransformer
m = SentenceTransformer("intfloat/multilingual-e5-small", device="cpu")
A = m.encode(["query: Paciente refere dor torácica."], normalize_embeddings=True)
N = m.encode(["query: Paciente nega dor torácica."], normalize_embeddings=True)
print(round(float((A @ N.T)[0, 0]), 2))   # 0.96
```

(O `demo.py` normaliza com numpy; dá o mesmo.)

## Resultado (results/saida.txt)

Cosseno médio com a frase original:

| modelo | paráfrase | negação | outro achado | invertida | negação ≥ 0,85 | negação mais perto que a paráfrase | busca: 1º = paráfrase certa | busca: 1º = negação |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| blink-multilingual-64M (estático) | 0,347 | 0,848 | 0,056 | 0,999 | 19/30 | 27/30 | 3/30 | 27/30 |
| paraphrase-multilingual-MiniLM-L12-v2 | 0,577 | 0,707 | 0,249 | 0,975 | 8/30 | 20/30 | 8/30 | 14/30 |
| multilingual-e5-small | 0,914 | 0,956 | 0,855 | 0,996 | 30/30 | 27/30 | 3/30 | 27/30 |

- **Paráfrase acima de 0,85**: 1 de 30 no blink, 1 de 30 no MiniLM, 30 de 30 no e5-small.
- **Negação nos 3 primeiros da busca**: 30, 28 e 30 de 30.
- **Outro achado (sem relação) acima de 0,85**: 0, 0 e 17 de 30. O próprio cartão do e5 avisa que os cossenos dele ficam entre 0,7 e 1,0 e que o que importa é a ordem, não o valor.
- **O estático não vê ordem**: o blink faz a média dos vetores de token, sem posição, então frase invertida com as mesmas palavras dá 1,000 (13 de 15; nos outros 2 muda o gênero de uma palavra ou o artigo, e dá 0,993). Os transformers veem a ordem, mas a diferença fica pequena: a menor similaridade foi 0,856 (MiniLM, "Tosse melhorou, dispneia piorou").
- Execução: Linux, CPU, Python 3.13.18. Versões em `results/versoes.txt`. Rodei duas vezes e a `saida.txt` saiu igual, fora os tempos de carga.

## Limites honestos

- **Frases curtas e escritas por mim.** 30 achados, uma frase cada. Nota de enfermagem de verdade é mais longa e mistura vários achados; num texto longo, a palavra "nega" pesa menos ainda no vetor. Não testei texto longo.
- **A paráfrase é difícil de propósito.** Ela troca quase todas as palavras ("Cianose de extremidades" e "Pontas dos dedos arroxeadas"), enquanto a negação troca ou acrescenta uma ou duas. O teste mede o quanto o embedding segue as palavras em vez do sentido; com paráfrases que repetem palavras, a vantagem da negação provavelmente cai. Não testei.
- **Amostra pequena.** 30 achados e 15 pares, sem intervalo de confiança. 20 de 30 no MiniLM é tendência, não regra.
- **Escalas diferentes.** Compare cada modelo com ele mesmo; o valor absoluto do cosseno não se compara entre modelos (o e5 põe quase tudo entre 0,8 e 1,0).
- **Três modelos pequenos.** Não testei modelos grandes nem de API paga (OpenAI, Cohere, Voyage), nem reranker. Um modelo maior pode separar melhor a negação; o número daqui não vale pra ele.
- **Busca de brinquedo.** Índice de 60 frases, onde cada pergunta tem a própria negação no índice de propósito. Mostra o mecanismo, não a taxa de erro de um RAG real.
- **O corte de 0,85** vem da aula do bootcamp que inspirou o teste (citada no artigo) e é exemplo de um modelo; aqui ele serve de régua fixa pra mostrar que não se transfere entre modelos.

## Fonte

- `sentence-transformers` 6.3.0 (Apache-2.0): https://github.com/UKPLab/sentence-transformers · documentação https://sbert.net
- `paraphrase-multilingual-MiniLM-L12-v2` (Apache-2.0, 384 dimensões): https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2
- `multilingual-e5-small` (MIT, prefixo "query: " pra tarefa simétrica, conforme o cartão do modelo): https://huggingface.co/intfloat/multilingual-e5-small · Wang et al., "Multilingual E5 Text Embeddings: A Technical Report", 2024, arXiv:2402.05672
- `model2vec` 0.13.0 e `blink-multilingual-64M` (MIT): https://github.com/MinishLab/model2vec · https://huggingface.co/minishlab/blink-multilingual-64M
- Negação em embeddings: Ettinger, "What BERT Is Not: Lessons from a New Suite of Psycholinguistic Diagnostics for Language Models", TACL 2020, DOI 10.1162/tacl_a_00298.
- Demo vizinha, com os mesmos modelos estáticos: [28-busca-estatica-pt](../28-busca-estatica-pt/).

NursIA é pesquisa do PPGINFOS/UFSC, com bolsa FAPESC. Licença MIT, como o resto do repositório.
