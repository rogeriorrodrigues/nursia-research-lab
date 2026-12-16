# 28 · Busca sem GPU em português: model2vec 0.13.0 contra BM25

O `model2vec` 0.13.0 (PyPI, 12/12/2026) trouxe dois tipos de modelo estático, que não rodam transformer na hora da busca: cada token vira um vetor pronto e o texto é a soma deles. O `blink-multilingual-64M` é denso (embedding de 256 dimensões). O `shimmer-multilingual` é esparso e o README do projeto diz que ele "outperforms BM25 on all five multilingual retrieval benchmarks we tested". Esta demo testa as duas coisas num caso nosso: achar a evolução de enfermagem certa quando a pergunta vem com o termo técnico ("dispneia aos esforços") e quando vem em linguagem leiga ("falta de ar quando anda um pouco").

Resultado (15/12/2026, Linux, CPU): com o termo técnico, todo mundo acerta (BM25 39 de 40 em 1º lugar, os outros 40 de 40). Com a pergunta leiga, o BM25 pôs a nota certa em 1º lugar em **6 de 40**; o shimmer, em **12 de 40**; o blink denso, em **15 de 40**; o híbrido BM25 + denso (RRF), em 13 de 40. Nos 3 primeiros: 9, 17, 23 e 23. O BM25 nem devolveu a nota certa em 29 das 40 perguntas leigas. Os dois modelos juntos ocupam 301 MB em disco e codificaram as 120 frases em 2 ms cada um, depois de carregados.

*English: model2vec 0.13.0 (released 12 Dec 2026) ships static models: shimmer-multilingual (sparse, sold as a BM25 replacement) and blink-multilingual-64M (dense). On 40 synthetic Brazilian Portuguese nursing notes and 80 queries, all methods found the right note first for queries using the clinical term (BM25 39/40, others 40/40). For lay-language queries, top-1 hits were BM25 6/40, shimmer 12/40, blink 15/40 and a BM25 + dense RRF hybrid 13/40. CPU only, no GPU, no API key.*

Artigo: https://rogerio.eti.br/busca-sem-gpu-model2vec-bm25/

## Como rodar (3 comandos)

Python 3.11+. O teste não precisa de rede nem de modelo.

```bash
git clone https://github.com/rogeriorrodrigues/nursia-research-lab && cd nursia-research-lab/demos/28-busca-estatica-pt
pip install -r requirements.txt
python3 gera_corpus.py && python3 demo.py && python3 -m pytest tests -q   # 40 notas, 80 perguntas, 4 métodos; grava results/
```

CPU, sem GPU, sem chave de API, sem conta. Na primeira execução o `demo.py` baixa os dois modelos do Hugging Face (cerca de 300 MB). Sem `HF_TOKEN`, o download é anônimo e pode ficar lento.

## O que tem aqui

- `gera_corpus.py`: 40 evoluções de enfermagem curtas, escritas à mão, cada uma com um achado (dispneia, hipoglicemia, flebite, delirium, epistaxe...). Cada nota tem duas perguntas que só ela responde: uma com o termo técnico, outra em linguagem leiga. Grava `dados/corpus.jsonl` e `dados/perguntas.jsonl`.
- `demo.py`: BM25 de referência (Okapi, k1=1,5, b=0,75, sem stemming, lista curta de palavras vazias), `shimmer-multilingual` (`SparseStaticModel`, `encode_document` e `encode_query`, produto escalar), `blink-multilingual-64M` (`StaticModel.encode`, cosseno) e híbrido BM25 + denso por Reciprocal Rank Fusion (k=60). Mede acerto em 1º lugar, nos 3 primeiros e MRR, separado por tipo de pergunta.
- `tests/test_busca.py`: confere o corpus, o BM25 e a fusão, e que o resultado gravado tem o BM25 abaixo do denso nas perguntas leigas.
- `results/`: `saida.txt` (tabela e posição de cada pergunta leiga), `resultado.json` (tudo), `acertos.png` (gráfico), `versoes.txt`, `pytest.txt`.

O núcleo da comparação:

```python
from model2vec import StaticModel
from model2vec.sparse import SparseStaticModel

sp = SparseStaticModel.from_pretrained("minishlab/shimmer-multilingual")
s_sp = (sp.encode_query(perguntas) @ sp.encode_document(notas).T).toarray()

dn = StaticModel.from_pretrained("minishlab/blink-multilingual-64M")
D, Q = dn.encode(notas), dn.encode(perguntas)
D /= np.linalg.norm(D, axis=1, keepdims=True); Q /= np.linalg.norm(Q, axis=1, keepdims=True)
s_dn = Q @ D.T
```

## Resultado (results/saida.txt)

| método | técnica: 1º lugar | top 3 | MRR | leiga: 1º lugar | top 3 | MRR |
|---|---:|---:|---:|---:|---:|---:|
| BM25 | 39/40 | 40 | 0,988 | 6/40 | 9 | 0,200 |
| shimmer-multilingual (esparso) | 40/40 | 40 | 1,000 | 12/40 | 17 | 0,397 |
| blink-multilingual-64M (denso) | 40/40 | 40 | 1,000 | 15/40 | 23 | 0,517 |
| híbrido BM25 + denso (RRF) | 40/40 | 40 | 1,000 | 13/40 | 23 | 0,492 |

- **MRR** (mean reciprocal rank): média de 1/posição da nota certa. 1,0 é sempre em 1º lugar; 0,5 é, em média, em 2º.
- Nota certa que não voltou no resultado conta como erro (MRR 0). Isso aconteceu em 29 perguntas leigas no BM25, 7 no shimmer e nenhuma no denso e no híbrido (a busca densa devolve todas as notas, mesmo com cosseno negativo).
- Das 40 perguntas leigas, 29 não têm nenhuma palavra de conteúdo em comum com a nota certa. Em 19, o BM25 deu zero pra todas as 40 notas e voltou vazio.
- O único erro técnico do BM25 (`insônia associada a ansiedade`) foi por causa de "associada": a palavra também está na nota de vertigem e puxou ela pro 1º lugar.
- O híbrido não melhorou o denso nas leigas (13 contra 15 em 1º lugar, 23 e 23 nos 3 primeiros): quando o BM25 volta vazio, ele não ajuda; quando volta a nota errada, atrapalha.
- Tempo, CPU, modelo já baixado: carga de 1,4 s (shimmer) e 1,3 s (blink); codificar 40 notas e 80 perguntas, 2 ms em cada. Os tempos variam alguns décimos entre rodadas. Em disco: shimmer 33,6 MB, blink 267,7 MB.

## Limites honestos

- **Corpus pequeno e escrito por mim.** 40 notas, 1 achado por nota, perguntas escritas por quem conhece as notas. Num prontuário de verdade, com milhares de notas parecidas, os números mudam. Serve pra comparar os métodos entre si, não pra prometer taxa de acerto.
- **Pergunta leiga é o caso difícil de propósito.** Em 29 das 40 não há palavra em comum. Isso é o que separa busca lexical de busca semântica; não é a média de uso de um sistema.
- **BM25 sem stemming e sem sinônimos.** Um BM25 com radicalização em português ("inchado" e "inchaço") ou com dicionário de sinônimos clínicos fecharia parte da diferença. Não testei.
- **Uma rodada, sem variação.** Os modelos são determinísticos e o corpus é fixo, então rodar de novo dá o mesmo número (conferido num venv limpo). Isso não é intervalo de confiança.
- **Não comparei com embedding de transformer** (por exemplo, um modelo de sentence-transformers). O blink é estático: é mais rápido e menor, e o próprio projeto diz que fica abaixo dos melhores transformers.
- **Benchmark do fabricante.** A frase "outperforms BM25 on all five multilingual retrieval benchmarks" é do README do model2vec. Aqui o shimmer ganhou do BM25 nas perguntas leigas (12 contra 6) e ficou 40 contra 39 nas técnicas; é um teste pequeno, não confirma nem desmente o benchmark deles.

## Fonte

- `model2vec` 0.13.0, licença MIT, PyPI 12/12/2026: https://pypi.org/project/model2vec/ · repositório https://github.com/MinishLab/model2vec · documentação https://minish.ai/packages/model2vec/introduction
- Modelos: https://huggingface.co/minishlab/shimmer-multilingual (criado em 08/12/2026) e https://huggingface.co/minishlab/blink-multilingual-64M (MIT).
- BM25: Robertson e Zaragoza, "The Probabilistic Relevance Framework: BM25 and Beyond", Foundations and Trends in Information Retrieval, 2009, DOI 10.1561/1500000019.
- RRF: Cormack, Clarke e Buettcher, "Reciprocal Rank Fusion outperforms Condorcet and individual Rank Learning Methods", SIGIR 2009, DOI 10.1145/1571941.1572114.
- Versões desta execução: `results/versoes.txt`.

NursIA é pesquisa do PPGINFOS/UFSC, com bolsa FAPESC. Licença MIT, como o resto do repositório.
