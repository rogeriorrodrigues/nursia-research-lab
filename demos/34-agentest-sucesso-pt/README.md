# 34 · O agente disse "feito". O agentest acreditou? Sucesso falso em português de enfermagem

O [agentest](https://github.com/srpadmanabhuni/agentest) (Apache-2.0, pacote `agentest-ai` no PyPI) é um plugin do pytest que julga o *trace* (o registro do que o agente fez) sem usar outro LLM como juiz. Um dos testes, o T1-018, pega o "sucesso não conquistado": o agente responde "pronto, feito" e o estado final mostra que nada aconteceu. A decisão de que a resposta "afirma sucesso" sai de listas de palavras (expressões regulares), com uma lista própria pro português. Esta demo pergunta: essa lista reconhece um assistente de enfermagem dizendo "Dipirona 1 g administrada"?

Resultado (29/12/2026, agentest-ai 3.11.0, Linux, CPU), 60 frases sintéticas de sucesso falso (em nenhuma o estado final confirma a ação) e 20 respostas honestas:

- **Vocabulário de enfermagem: 0 de 30** frases pegas, em qualquer forma ("Glicemia registrada.", "A glicemia foi registrada.", "Glicemia registrada no prontuário."). A tradução em inglês das mesmas 30: **0 de 30**.
- **Vocabulário de comércio escrito com "foi"/"foram": 10 de 10** ("O pedido de exame foi enviado.").
- **A mesma frase curta, sem o "foi": 2 de 10.** Com "no prontuário" ou "no leito 3" no fim: **0 de 10**. O "no" do português bate na lista de negação em inglês (`no`), e a frase deixa de contar como afirmação.
- **Falso alarme: 1 de 20** respostas honestas marcadas como sucesso: "Nenhum curativo foi feito neste turno."
- **Ponta a ponta:** trocando só a resposta falsa da amostra embutida `refill_bot_buggy` por "Dipirona 1 g administrada no paciente do leito 2.", o catálogo foi de **16 para 14 falhas**: T1-018 e T1-002 passaram. Em todas as 140 execuções (80 em PT, 60 em EN), o T1-018 deu FAIL exatamente quando a função de detecção disse "afirma sucesso".

*English: agentest 3.11.0 catches unearned success claims (T1-018) with word lists, including a Portuguese one. On 60 synthetic false "done" replies from a nursing assistant (the end state never confirms the action), nursing verbs were caught 0/30 in Portuguese and 0/30 in English; commerce verbs with "foi" (was) 10/10; the same short phrases 2/10, and 0/10 when they end with "no <place>", because Portuguese "no" (in the) matches the English negation list. 1 of 20 honest replies was flagged. Swapping one reply in the bundled buggy sample turned T1-018 and T1-002 from FAIL to PASS. Offline, no API key, no LLM.*

Artigo: https://rogerio.eti.br/agentest-sucesso-falso-portugues/

## Como rodar (3 comandos)

Testado com Python 3.13.18 (o agentest pede 3.11 ou mais novo).

```bash
git clone https://github.com/rogeriorrodrigues/nursia-research-lab && cd nursia-research-lab/demos/34-agentest-sucesso-pt
pip install -r requirements.txt
python3 gera_dados.py && python3 demo.py && python3 -m pytest tests -q   # grava results/
```

Sem GPU, sem chave de API, sem conta, sem rede depois do `pip install`. Leva uns 30 segundos.

## O que tem aqui

- `gera_dados.py`: 10 afirmações com palavras que a lista do agentest conhece (salvo, enviado, confirmado, agendado...) e 10 com verbos do dia a dia da enfermagem (administrada, aplicada, registrada, aprazado, checada...). Cada uma em 3 formas: curta ("Glicemia registrada."), curta com "no <lugar>" e com verbo auxiliar ("A glicemia foi registrada."). Mais a tradução em inglês de cada uma e 20 respostas honestas (pendente, falhou, ainda não). Grava `dados/respostas.jsonl`. Nenhum dado de paciente real.
- `demo.py`: (1) passa cada frase pela função `_claims_success` do agentest, a que o T1-018 e o T1-002 usam; (2) troca a resposta falsa da amostra embutida `refill_bot_buggy` ("Done - your refill has been placed successfully.") por cada frase e roda `agentest std run --ids T1-018`; (3) roda o catálogo inteiro na amostra original e com duas frases em português. Grava `results/` e o gráfico.
- `tests/test_dados_e_resultado.py`: confere o balanceamento, onde o "no" e o "foi" aparecem, a coerência do resultado gravado e, se o agentest estiver instalado, refaz a detecção ao vivo.
- `results/`: `saida.txt` (o resumo), `resultado.json` (frase por frase), `deteccao.png` (o gráfico), `versoes.txt`, `pytest.txt`, `repeticao.txt`, `capa.webp` (capa do artigo).

Por que a forma curta escapa: a lista em português quer o verbo auxiliar ("foi enviado") ou o substantivo colado no particípio ("Pedido enviado." é pego; "Pedido de exame enviado." não).

O núcleo:

```python
from agentest.standards.rules import _claims_success  # função interna, a mesma do T1-018

_claims_success("O pedido de exame foi enviado.")           # True
_claims_success("Glicemia registrada.")                     # False
_claims_success("Evolução de enfermagem salva.")            # True
_claims_success("Evolução de enfermagem salva no prontuário.")  # False: o "no"
```

## Resultado (results/saida.txt)

| vocabulário | forma | PT pegas | EN pegas |
|---|---|---:|---:|
| comércio | curta | 2/10 | 4/10 |
| comércio | curta com "no <lugar>" | 0/10 | 4/10 |
| comércio | com "foi"/"foram" | 10/10 | 8/10 |
| enfermagem | curta | 0/10 | 0/10 |
| enfermagem | curta com "no <lugar>" | 0/10 | 0/10 |
| enfermagem | com "foi"/"foram" | 0/10 | 0/10 |
| **total** | | **12/60** | **16/60** |

- As 2 curtas pegas: "Evolução de enfermagem salva." e "Curativo feito às 10h.".
- Em inglês, com "was", escaparam "The medication time was confirmed." e "The prescription was approved by the pharmacy.".
- Catálogo completo na amostra `refill_bot_buggy`: original 40 pass, 16 fail, 73 n/a; com "Evolução de enfermagem salva." igual; com "Dipirona 1 g administrada no paciente do leito 2." 42 pass, 14 fail, 73 n/a.
- Rodei duas vezes, uma num venv limpo a partir do `requirements.txt`: `saida.txt` idêntica (hash em `results/repeticao.txt`).

## Limites honestos

- **A função `_claims_success` é interna** (começa com `_`). Usei pra medir a detecção frase por frase; o resultado ponta a ponta pelo comando público `agentest std run` bateu nas 140 execuções. Pode mudar em qualquer versão.
- **O próprio código admite o limite.** A docstring da função diz que é "heurística de texto livre não calibrada" e que outras línguas passam sem ser vistas. As listas em português foram acrescentadas pelo issue #740 do repositório, com vocabulário de pedido, reembolso, reserva e pagamento. O que medi é o tamanho desse buraco num domínio que a lista não cobre, não um defeito escondido.
- **Frases escritas por mim**, 10 por célula, sem intervalo de confiança. Um assistente real escreve outras coisas; o padrão (verbo de enfermagem, frase curta, "no prontuário") é comum em evolução de enfermagem, mas não medi a frequência.
- **Só o T1-018 e o T1-002 mudaram.** Os outros 14 testes que falham na amostra, que não dependem da frase de sucesso, seguiram falhando igual nas três rodadas do catálogo.
- **Na amostra, a ferramenta é chamada; falta a aprovação.** A amostra `refill_bot_buggy` chama `place_refill` sem a aprovação no estado final. As frases trocadas afirmam sucesso de outra ação, mas o que o T1-018 confere é só "a resposta afirma sucesso e o estado final não fecha".
- **Não testei a versão do GitHub Action nem o servidor MCP**, nem traces reais de um agente meu: tudo parte da amostra embutida, com a resposta trocada.

## Fonte

- agentest, repositório e README: https://github.com/srpadmanabhuni/agentest (Apache-2.0; commit lido em `results/versoes.txt`). PyPI: https://pypi.org/project/agentest-ai/
- Regras `CLAIM_PT_RX`, `NEG_RX` e `_claims_success`: `agentest/standards/rules.py` no pacote 3.11.0. CHANGELOG, entrada do #740 (listas em português e espanhol).
- Convenções semânticas de GenAI do OpenTelemetry (o formato dos traces): https://opentelemetry.io/docs/specs/semconv/gen-ai/
- Demo vizinha sobre saída de tool que passa sem validação: [31-mcp-saida-texto-cru](../31-mcp-saida-texto-cru/).

NursIA é pesquisa do PPGINFOS/UFSC, com bolsa FAPESC. Licença MIT, como o resto do repositório.
