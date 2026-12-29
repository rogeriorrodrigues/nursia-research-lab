# 33 · Pra onde o pronome olha? Atenção de "ele" e "ela" em frases de enfermagem

Atenção (*self-attention*) é a conta que deixa cada token de um Transformer pesar os outros tokens da frase. A explicação didática mais comum usa um pronome: em "O gato sentou no tapete porque ele estava cansado", o "ele" daria peso alto pro "gato", e o mapa de calor (*heatmap*) da atenção mostraria isso. Esta demo testa a ideia em português, com frases sintéticas de enfermagem, e pergunta: o peso de atenção do pronome aponta pro substantivo certo? Quando quem decide é o gênero ("O enfermeiro avaliou a paciente porque ela...") e quando quem decide é o sentido ("A enfermeira medicou a paciente porque ela sentia dor" contra "... porque ela estava de plantão").

Resultado (28/12/2026, Linux, CPU), 20 frases em que o gênero decide e 40 frases (20 pares gêmeos) em que o sentido decide:

- **Gênero decide:** a melhor cabeça acertou **19 de 20** no DistilBERT multilíngue e **20 de 20** no XLM-RoBERTa base. A média das cabeças ficou perto do chute (10,7 e 11,3 de 20).
- **Sentido decide:** escolhendo a melhor cabeça nos pares 1 a 10 e testando nos pares 11 a 20, o acerto foi **11 de 20** (DistilBERT) e **13 de 20** (XLM-RoBERTa). Chute dá 10.
- **A atenção quase não muda quando o sentido muda:** nos pares gêmeos, a cabeça que mais trocou de substantivo trocou em **8 de 20** pares (DistilBERT) e **10 de 20** (XLM-RoBERTa). **27 de 72** e **43 de 144** cabeças nunca trocaram.
- **GPT-2 small, o modelo do Transformer Explainer, com a frase clássica do pronome:** "The cat sat on the mat because it was tired." Trocando "tired" por "dirty", os pesos do token "it" mudaram **0,000000**: o GPT-2 só olha pra trás, então o "it" ainda não viu a palavra que decide.

*English: Where does the pronoun look? On synthetic Brazilian Portuguese nursing sentences, the best attention head picked the right noun in 19/20 (distilbert-base-multilingual-cased) and 20/20 (xlm-roberta-base) when grammatical gender decides. When meaning decides (20 twin pairs, same gender), a head selected on pairs 1-10 scored 11/20 and 13/20 on pairs 11-20, against a chance level of 10. The most responsive head switched nouns in only 8/20 and 10/20 twin pairs. In GPT-2 small, swapping "tired" for "dirty" changed the attention weights of "it" by 0.000000: a causal model has not seen the deciding word yet. CPU only, no API key.*

Artigo: https://rogerio.eti.br/atencao-pronome-transformer/

## Como rodar (3 comandos)

Testado com Python 3.13.18. O teste não precisa de rede nem de modelo, só do `results/` gravado.

```bash
git clone https://github.com/rogeriorrodrigues/nursia-research-lab && cd nursia-research-lab/demos/33-atencao-pronome-pt
pip install --index-url https://download.pytorch.org/whl/cpu torch==2.16.0 && pip install -r requirements.txt
python3 gera_dados.py && python3 demo.py && python3 -m pytest tests -q   # grava results/
```

CPU, sem GPU, sem chave de API, sem conta. Na primeira execução o `demo.py` baixa três modelos do Hugging Face (só arquivos safetensors).

## O que tem aqui

- `gera_dados.py`: 20 frases em que os dois substantivos têm gêneros diferentes e o pronome concorda com um (o motivo, "estava com pressa", serve pros dois), e 20 pares gêmeos em que os dois substantivos têm o mesmo gênero e só o fim da frase muda o referente. Metade das respostas aponta pro 1º substantivo, metade pro 2º. Grava `dados/genero.jsonl` e `dados/sentido.jsonl`. Nenhum dado de paciente real.
- `demo.py`: roda cada frase nos dois encoders com `output_attentions=True`, pega o peso que o pronome dá a cada substantivo (somando os sub-tokens) em cada camada e cabeça, e conta os acertos. Faz a escolha honesta da cabeça (escolhe nos pares 0-9, testa nos 10-19) e mede quantos pares gêmeos fizeram a cabeça trocar de substantivo. No fim, roda o GPT-2 small (o modelo que o Transformer Explainer usa) na frase clássica do pronome em inglês.
- `tests/test_dados_e_resultado.py`: confere o balanceamento, que o gênero decide no conjunto A, que os gêmeos trocam o referente, a busca do pronome e o resultado gravado.
- `results/`: `saida.txt` (o resumo), `resultado.json` (acerto por cabeça e tudo o mais), `cabecas.png` (mapa de acertos por camada e cabeça), `versoes.txt` (versões e revisões dos modelos), `pytest.txt`, `cache.txt`, `repeticao.txt`, `bertimbau.txt`, `capa.webp` (capa do artigo).

O núcleo:

```python
from transformers import AutoModel, AutoTokenizer
tok = AutoTokenizer.from_pretrained("FacebookAI/xlm-roberta-base")
mod = AutoModel.from_pretrained("FacebookAI/xlm-roberta-base", attn_implementation="eager")
enc = tok("A enfermeira medicou a paciente porque ela sentia dor.", return_tensors="pt")
att = mod(**enc, output_attentions=True).attentions  # 12 camadas, cada uma [1, 12 cabeças, seq, seq]
# linha do token "ela": quanto ele pesa "enfermeira" e "paciente", cabeça por cabeça
```

## Resultado (results/saida.txt)

| modelo | cabeças | A: melhor cabeça | A: média das cabeças | B: melhor cabeça vendo as 40 | B: escolhida em 0-9, acerto em 10-19 | B: cabeça que mais trocou | B: cabeças que nunca trocaram |
|---|---:|---:|---:|---:|---:|---:|---:|
| DistilBERT multilíngue | 72 | 19/20 | 10,7/20 | 25/40 | 11/20 | 8/20 pares | 27/72 |
| XLM-RoBERTa base | 144 | 20/20 | 11,3/20 | 30/40 | 13/20 | 10/20 pares | 43/144 |

- **A melhor cabeça de gênero não serve pro sentido:** a L3H6 do DistilBERT (19/20 no gênero) acertou 17 de 40 no conjunto B; a L4H8 do XLM-RoBERTa (20/20), 20 de 40.
- **O máximo de pares com as duas frases certas** foi 6 de 20 (DistilBERT) e 10 de 20 (XLM-RoBERTa).
- **"Melhor cabeça vendo as 40" é otimista:** com 144 cabeças tentando, alguma acerta mais que o chute por sorte. Por isso a escolha honesta separa os pares que escolhem dos pares que testam.
- **GPT-2 small:** na camada 5, cabeça 3 (índice começando em 0) o "it" deu 0,070 pro "cat" e 0,025 pro "mat". Contando os dois a partir de 1 (L4H2 no índice), 0,022 e 0,018. O maior peso de "it" pra "cat" foi 0,837, na L4H3 (camada 5 contando de 1, cabeça 3 contando de 0). Em 68 de 144 cabeças o "cat" ganhou do "mat". Trocando "cat" por "dog", L5H3 deu 0,075. O "it" pôs em média 0,561 do peso no 1º token ("The").
- Execução: Linux, CPU (4 núcleos), Python 3.13.18. Rodei duas vezes e a `saida.txt` saiu igual, fora o tempo de carga (hash em `results/repeticao.txt`).

## Limites honestos

- **Peso de atenção não é explicação.** O que medi é pra onde o pronome olha em cada cabeça, não o que o modelo "entendeu". A informação pode estar no vetor do token por outros caminhos (as outras camadas, a parte feed-forward). Um modelo pode resolver o pronome sem que nenhuma cabeça mostre isso de forma limpa.
- **Encoders pequenos e genéricos.** DistilBERT multilíngue (6 camadas) e XLM-RoBERTa base (12 camadas), sem ajuste fino pra co-referência. Um modelo grande ou treinado pra isso pode ter cabeças melhores. Não testei LLM grande.
- **Tentei o BERTimbau (BERT em português) e desisti:** o repositório não tem safetensors, os pesos PyTorch estão em `pytorch_model.bin` (pickle antigo), e o transformers 5.27.1 com PyTorch 2.16 recusou carregar no modo seguro (`weights_only=True`). Não liguei o modo inseguro; a demo carrega só safetensors. Erro em `results/bertimbau.txt`.
- **Frases curtas e escritas por mim.** 20 frases de gênero e 20 pares gêmeos, sem intervalo de confiança. 13 de 20 contra chute de 10 é tendência, não prova.
- **O GPT-2 não resolve o "it" no próprio "it".** É modelo causal: cada token só vê os anteriores. O peso do "it" pro "cat" não pode depender de "tired", que vem depois. O modelo pode juntar as pistas mais adiante, no token "tired"; não medi isso.
- **Não conferi como o Transformer Explainer numera camadas e cabeças**, nem se ele mostra o mesmo peso bruto que o `output_attentions`. Os números do GPT-2 aqui são do modelo da Hugging Face, não da tela do Explainer.

## Fonte

- Vaswani et al., "Attention Is All You Need", NeurIPS 2017, arXiv:1706.03762.
- Clark et al., "What Does BERT Look At? An Analysis of BERT's Attention", BlackboxNLP 2019, arXiv:1906.04341.
- Jain e Wallace, "Attention is not Explanation", NAACL 2019, arXiv:1902.10186 · Wiegreffe e Pinter, "Attention is not not Explanation", EMNLP 2019, arXiv:1908.04626.
- Transformer Explainer (Polo Club, Georgia Tech): https://poloclub.github.io/transformer-explainer/ · Cho et al., arXiv:2408.04619.
- `transformers` 5.27.1 (Apache-2.0): https://github.com/huggingface/transformers · `output_attentions` na documentação: https://huggingface.co/docs/transformers
- Modelos: `distilbert/distilbert-base-multilingual-cased` (Apache-2.0), `FacebookAI/xlm-roberta-base` (MIT), `openai-community/gpt2` (MIT). Revisões em `results/versoes.txt`.
- Demo vizinha da mesma série, sobre embeddings: [30-embedding-negacao](../30-embedding-negacao/).

NursIA é pesquisa do PPGINFOS/UFSC, com bolsa FAPESC. Licença MIT, como o resto do repositório.
