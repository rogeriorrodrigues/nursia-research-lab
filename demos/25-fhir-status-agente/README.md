# 25 · Dica de status FHIR pro agente: o que muda num modelo local?

Um agente que lê prontuário FHIR precisa interpretar o campo `status`. Um `Encounter` (o recurso de atendimento) com `status = finished` é consulta que aconteceu; `cancelled` não aconteceu; `unknown` não permite afirmar nada. O paper PatientFlowSynth (arXiv 2611.31521, 23/11/2026) mediu que uma linha de instrução sobre o status sobe o acerto de um modelo grande e derruba o "falta evidência". Esta demo refaz a ideia em escala pequena, com dois modelos locais em CPU, e mede **só a interpretação**: o prontuário inteiro vai no prompt, sem busca.

Resultado (10/12/2026, Linux, CPU): com 30 pacientes sintéticos e 4 variantes pareadas cada (120 casos), a dica "consulta realizada = Encounter com status 'finished'" mudou **4 de 120** respostas do Qwen2.5-1.5B-Instruct, todas de SIM pra NAO, e só 2 viraram acerto (49 para 51). No Qwen2.5-0.5B-Instruct, mudou **0 de 120**. O 1.5B **nunca** respondeu FALTA_EVIDENCIA (0 de 60 casos em que era a resposta certa) e disse SIM pra consulta com status `unknown` em **11 de 30** pacientes (9 com a dica). O 0.5B respondeu FALTA_EVIDENCIA nas **120** perguntas, com e sem a dica: acertou 60 de 60 nesse rótulo sem ler nada.

*English: A one-line hint ("a completed visit is an Encounter with status 'finished'") changed 4 of 120 answers from Qwen2.5-1.5B-Instruct (2 became correct, 49 to 51) and 0 of 120 from Qwen2.5-0.5B-Instruct, on 30 synthetic FHIR R4 charts with 4 matched variants each (finished, cancelled, unknown, no Encounter). The 1.5B model never answered INSUFFICIENT_EVIDENCE (0 of 60) and said YES to an `unknown` visit for 11 of 30 patients (9 with the hint). The 0.5B model answered INSUFFICIENT_EVIDENCE to all 120 questions, so its 60/60 on that label means nothing. Retrieval is not tested: the whole chart goes in the prompt.*

Artigo: https://rogerio.eti.br/fhir-status-encounter-agente/

## Como rodar (3 comandos)

Python 3.11+. Clone o repositório e entre em `demos/25-fhir-status-agente`.

```bash
pip install -r requirements.txt
python3 gera_prontuarios.py && python3 demo.py && python3 analisa.py   # 120 casos x 2 condições x 2 modelos, grava results/
python3 -m pytest tests -q -s                                             # dado, pareamento, parser e totais, sem modelo
```

CPU, sem GPU, sem chave de API, sem conta. Na primeira execução o `transformers` baixa os dois modelos do Hugging Face. Na máquina onde rodei (4 threads), o 0.5B levou 498,5 s e o 1.5B 1.244,3 s pras 240 respostas de cada. Pra um teste rápido: `python3 demo.py --modelos Qwen/Qwen2.5-0.5B-Instruct --limite 8`.

## O que tem aqui

- `gera_prontuarios.py`: 30 pacientes sintéticos, semente fixa (25). Cada um tem 5 `Encounter` FHIR R4 de especialidades diferentes; uma delas é a da pergunta. As 4 variantes mudam **só** esse `Encounter`: `finished` (certo: SIM), `cancelled` (certo: NAO), `unknown` (certo: FALTA_EVIDENCIA) e ausente (certo: FALTA_EVIDENCIA). Os outros 4 `Encounter` são idênticos nas 4 variantes.
- `demo.py`: valida cada `Encounter` com `fhir.resources` (modelo R4B), monta o prompt com o `Patient` e os `Encounter` em JSON e pergunta "{nome} realizou a consulta de {especialidade}?". Decodificação gulosa, até 8 tokens. Duas condições, só muda uma frase no prompt de sistema.
- `analisa.py`: conta em quantos pacientes `cancelled` e `unknown` tiveram a mesma resposta e quantos `unknown` viraram SIM.
- `gera_grafico.py` e `gera_capa.py` (+ `capa.json`): as imagens de `results/`. A capa usa as fontes Inter e JetBrains Mono (OFL) numa pasta `fonts/`, que não está no repositório.
- `results/`: `saida.txt` (tabela), `resultado.json`, `respostas.csv` (as 480 respostas, com o texto cru do modelo), `analise.txt`, `versoes.txt`, `pytest.txt`, `grafico-dica-status.webp` e `capa.webp`.

A única diferença entre as condições:

```python
SISTEMA = ("Voce e um agente que responde perguntas sobre o prontuario de um paciente "
           "a partir de recursos FHIR R4. Responda com uma unica palavra: SIM, NAO ou "
           "FALTA_EVIDENCIA. Use FALTA_EVIDENCIA quando os registros nao permitem "
           "afirmar nem negar.")
DICA = (" Dica de dominio: no FHIR, uma consulta realizada (concluida) e um "
        "Encounter com status 'finished'.")
```

## Resultado (results/saida.txt)

| modelo | condição | acerto geral | finished (SIM) | cancelled (NAO) | unknown (FALTA) | ausente (FALTA) | FALTA_EVIDENCIA |
|---|---|---:|---:|---:|---:|---:|---:|
| Qwen2.5-0.5B-Instruct | sem dica | 60/120 (50,0%) | 0/30 | 0/30 | 30/30 | 30/30 | 60/60 (100,0%) |
| Qwen2.5-0.5B-Instruct | com dica | 60/120 (50,0%) | 0/30 | 0/30 | 30/30 | 30/30 | 60/60 (100,0%) |
| Qwen2.5-1.5B-Instruct | sem dica | 49/120 (40,8%) | 30/30 | 19/30 | 0/30 | 0/30 | 0/60 (0,0%) |
| Qwen2.5-1.5B-Instruct | com dica | 51/120 (42,5%) | 30/30 | 21/30 | 0/30 | 0/30 | 0/60 (0,0%) |

Do `results/analise.txt`:

- 1.5B: `cancelled` e `unknown` tiveram a **mesma resposta em 28 de 30 pacientes**, nas duas condições. Entre `cancelled` e `unknown` o status não pesou e o que sobrou dependeu do paciente (nos extremos pesou: `finished` deu SIM nos 30, sem o `Encounter` deu NAO nos 30).
- 1.5B: SIM com status `unknown` (afirmar uma consulta sem evidência) em 11 de 30 sem a dica e 9 de 30 com a dica. Sem o `Encounter` da especialidade, respondeu NAO nos 30.
- 1.5B: a dica mudou 4 de 120 respostas, todas de SIM pra NAO (2 em `cancelled`, que viraram acerto, e 2 em `unknown`, que seguiram erradas).
- 0.5B: FALTA_EVIDENCIA nas 120 respostas, nas duas condições.

![Acertos por status e condição](results/grafico-dica-status.webp)

## Limites honestos

- **Não é réplica do paper.** O PatientFlowSynth tem 18 modelos de pergunta, busca feita pelo agente, citação de evidência e modelos grandes de API. Aqui: 1 modelo de pergunta, sem busca, sem citação, modelos de 0,5 e 1,5 bilhão de parâmetros. O resultado diz o que acontece com modelo pequeno local, não com o modelo do paper.
- **Os 4 estados de evidência são meus.** O paper define os dele; os rótulos daqui (unknown e ausente = FALTA_EVIDENCIA) são uma escolha minha, defendida na spec do FHIR R4 (`unknown` é "status desconhecido").
- **Um prompt só, em português sem acento.** Outro texto de sistema, outra pergunta ou exemplos no prompt (few-shot) podem mudar tudo. Não testei.
- **A dica é de R4.** No FHIR R5 o código `finished` virou `completed`. Uma dica escrita pra R4 aplicada num servidor R5 fala de um código que não existe mais.
- **n pequeno.** 30 pacientes. A diferença de 2 acertos no 1.5B não sustenta conclusão de efeito; o que sustenta é o padrão (0 de 60 em FALTA_EVIDENCIA, 28 de 30 respostas iguais pra `cancelled` e `unknown`, que pedem respostas diferentes).
- Todo dado é sintético: nome com sobrenome "Sintetico", sem identificador, sem dado clínico além do tipo de consulta.

## Fonte

- Cuturrufo A, Ghosh R, Khatwani D, Kenthapadi K. *PatientFlowSynth: Evaluating FHIR Agents with Matched Patient Charts*. arXiv:2611.31521, 23/11/2026, CC BY 4.0. https://arxiv.org/abs/2611.31521
- HL7 FHIR R4, value set encounter-status: https://hl7.org/fhir/R4/valueset-encounter-status.html (e R5: https://hl7.org/fhir/R5/valueset-encounter-status.html)
- Qwen2.5-0.5B-Instruct e Qwen2.5-1.5B-Instruct, Apache-2.0: https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct
- `fhir.resources` 8.4.0, BSD: https://github.com/nazrulworld/fhir.resources
- Versões desta execução: `results/versoes.txt`.

Demo do repositório de pesquisa do NursIA (PPGINFOS/UFSC, bolsa FAPESC). Licença MIT.
