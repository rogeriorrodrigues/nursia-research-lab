# 26 · FHIR R4 lido pelo import padrão do fhir.resources (que é R5)

Desde a versão 7.0.0, o `fhir.resources` (biblioteca Python de modelos FHIR com Pydantic) usa **FHIR R5 como padrão**: `from fhir.resources.encounter import Encounter` é o Encounter do R5. Não existe mais subpacote R4; o mais perto é `fhir.resources.R4B`. Esta demo pega 200 recursos FHIR **R4** válidos e sintéticos, do tipo que um prontuário brasileiro troca (a RNDS é R4), e conta quantos o import padrão recusa, quais campos derrubam e o que passa calado.

Resultado (13/12/2026, Linux, Python 3.13.18, `fhir.resources` 8.4.0, `fhir-core` 1.1.13, `pydantic` 2.14.4):

| leitura | aceitos de 200 |
|---|---|
| `fhir.resources.R4B` | 200 |
| import padrão (R5) | **103** (97 recusados) |
| R5 depois de `r4_para_r5()` (34 linhas) | 200 |

- Encounter e MedicationRequest: **0 de 20** aceitos no R5. Patient, Practitioner, Observation e DiagnosticReport: 20 de 20.
- Campos que derrubaram: `Encounter.class` (Coding virou lista de CodeableConcept) e `Encounter.period` (virou `actualPeriod`) em 20 de 20; `medicationCodeableConcept` (virou `medication`, um CodeableReference) em 20; `AllergyIntolerance.type` (code virou CodeableConcept) em 16; `Procedure.performedDateTime` em 13; `reasonCode` (virou `reason`) em 33; `recorder`/`asserter` de Condition e AllergyIntolerance; `Immunization.education`; `Encounter.hospitalization`.
- O que passa calado: depois da conversão de estrutura, **8 de 20** Encounter seguem com `status: "finished"`, código que não existe no R5 (lá é `completed`), e o modelo R5 aceita. Aceita até `"status-que-nao-existe"`. A lista certa dos 9 códigos está nos metadados do campo (`json_schema_extra["enum_values"]`), mas a validação não usa.
- `Immunization.education` não existe no R5: o conversor descarta o campo em 7 recursos.

*English: Since 7.0.0, `fhir.resources` defaults to FHIR R5 and has no R4 subpackage (R4B is the closest). On 200 valid synthetic FHIR R4 resources, version 8.4.0's default import rejected 97 (Encounter and MedicationRequest 0 of 20), with only Pydantic "extra inputs"/"field required" errors and no word about the FHIR version. A 34-line converter made 200 of 200 pass, but the R5 model still accepted 8 Encounters with the R4-only status `finished`, and even a made-up status, although the R5 code list sits in the field metadata.*

Artigo: https://rogerio.eti.br/fhir-r4-fhir-resources-r5/

## Como rodar (3 comandos)

Python 3.11+. Clone o repositório e entre em `demos/26-fhir-r4-modelo-r5`.

```bash
pip install -r requirements.txt
python3 gera_recursos.py && python3 demo.py && python3 gera_grafico.py   # gera dados/, results/saida.txt, resultado.json e o gráfico
python3 -m pytest tests -q -s                                             # confere os números do artigo
```

Roda em menos de 1 segundo, sem rede depois do `pip`, sem GPU, sem chave.

## O que tem aqui

- `gera_recursos.py`: 200 recursos FHIR R4 sintéticos (10 tipos x 20, semente 26), campos opcionais sorteados. Nomes como "Ana Teste", telefone `+55 00 0000-NNNN`, sem nenhum documento de identificação. Todos passam no modelo R4B (o teste confere).
- `demo.py`: lê os 200 em R4B, no import padrão (R5) e de novo em R5 depois de `r4_para_r5()`; conta aceitos por tipo e os campos que derrubaram; testa o `Encounter.status`.
- `gera_grafico.py`, `gera_capa.py`: as imagens de `results/`. A capa usa Inter e JetBrains Mono (OFL), que não estão no repositório.
- `results/`: `saida.txt`, `resultado.json`, `erro-exemplo.txt` (a mensagem que o dev recebe), `versoes.txt`, `pytest.txt`, `grafico-r4-r5.webp`, `capa.webp`.

## Limites

- `r4_para_r5()` é um conversor **mínimo**: só cobre os campos que estes 200 recursos usam. Não é o mapa oficial R4↔R5 da HL7 (que existe em FHIR Mapping Language) e não serve pra produção.
- O dado é sintético e mais limpo que o real. Recursos reais têm extensões, perfis (os da RNDS, por exemplo) e campos que esta demo não gera; a conta de quebras pode ser maior ou menor.
- A biblioteca não tem R4, só R4B. Pros 10 tipos daqui, R4 e R4B têm a mesma forma, mas isso não vale pra todo recurso (R4B mexeu em recursos de medicamento regulado e evidência).
- Validação de modelo Pydantic não é validação FHIR completa: não checa invariantes, terminologia nem perfil. Pra isso, o validador oficial da HL7 ou o da Firely (demos 11 e 15).

## Referências

- fhir.resources: https://github.com/nazrulworld/fhir.resources (licença BSD), README "FHIR Version Info" e histórico da 8.4.0 (30/11/2026)
- Diferenças R4 → R5: https://hl7.org/fhir/R5/encounter.html, https://hl7.org/fhir/R5/medicationrequest.html, https://hl7.org/fhir/R5/valueset-encounter-status.html e https://hl7.org/fhir/R4/valueset-encounter-status.html

Licença MIT. Parte do repositório de pesquisa NursIA (PPGINFOS/UFSC, bolsa FAPESC). Como citar: Rodrigues, R. (2026). NursIA Research Lab, demo 26. https://github.com/rogeriorrodrigues/nursia-research-lab
