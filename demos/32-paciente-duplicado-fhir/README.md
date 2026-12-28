# 32 · Paciente duplicado entre dois sistemas FHIR: o que cada regra de casamento acha e o que ela funde errado

Dois cadastros sintéticos de `Patient` FHIR R4, uma UBS (200 pacientes) e um hospital (225), com 135 pessoas nos dois lados. Em cada par, o hospital escreveu o nome ou a data de um jeito diferente (9 tipos de variação, 15 pares de cada). No hospital também há 60 pessoas que só existem lá, 20 homônimos de pacientes da UBS e 10 homônimos com a mesma data de nascimento. A demo testa seis regras de casamento e conta duas coisas: quantas duplicatas cada uma acha e quantas vezes ela junta duas pessoas diferentes numa só.

Resultado (27/12/2026, Linux, CPU, `rapidfuzz` 4.0.1): nome e data exatos acharam **15 de 135** e juntaram as **10** pessoas homônimas com a mesma data. O CNS (sintético) achou **51 de 135**, sem fusão errada, porque só estava preenchido nos dois lados em 51 pares. Nome aproximado com data chegou a **120 de 135**, mas manteve as **10** fusões erradas. Usando o nome da mãe e o CNS como freio, as fusões caíram pra **1**. Somando o CNS quando ele existe, **125 de 135** com **1** fusão errada. As 10 que faltam são dia de nascimento digitado errado sem CNS nos dois lados.

*English: two synthetic FHIR R4 Patient registries (a primary care unit with 200 patients and a hospital with 225) share 135 people, each written with one of 9 name or birth-date variations. Exact name + birth date found 15 of 135 and merged all 10 same-name, same-birth-date pairs of different people. Fuzzy name + birth date found 120 but kept the 10 wrong merges. Using mother's name and a synthetic national health card number (CNS) as a brake cut wrong merges to 1; adding the CNS when both sides have it reached 125 of 135. Synthetic data, CPU only, no API key.*

Artigo: https://rogerio.eti.br/paciente-duplicado-fhir-casamento/

## Como rodar (3 comandos)

Testado em Python 3.13. Sem modelo, sem rede depois do pip, sem chave de API.

```bash
git clone https://github.com/rogeriorrodrigues/nursia-research-lab && cd nursia-research-lab/demos/32-paciente-duplicado-fhir
pip install -r requirements.txt
python3 gera_dados.py && python3 demo.py && python3 grafico.py && python3 -m pytest tests -q
```

## O que tem aqui

- `gera_dados.py`: gera `dados/ubs.json` e `dados/hospital.json` (Bundle `collection` com `Patient` R4), `dados/verdade.json` (os 135 pares certos e o tipo de cada) e `dados/homonimos.json` (rótulo dos registros sem par, só pro relatório). Semente 32. Nome da mãe na extensão padrão `patient-mothersMaidenName`; CNS em `identifier` com um `system` de demonstração. A UBS tem CNS em cerca de 70% dos registros; o hospital, em cerca de 50%, e o nome da mãe em cerca de 80%.
- `demo.py`: as seis regras e a avaliação. Grava `results/saida.txt` e `results/resultado.json`.
- `grafico.py`: desenha `results/regras.png`.
- `tests/test_casamento.py`: confere os dados e as duas afirmações centrais (o exato só acha os iguais e funde os homônimos; o freio de mãe e CNS derruba a fusão errada).
- `results/`: `saida.txt`, `resultado.json`, `regras.png`, `pytest.txt`, `versoes.txt` e `capa.webp` (capa do artigo).

## As seis regras

| regra | o que faz |
|---|---|
| `cns` | casa quando os dois lados têm o CNS e ele é igual |
| `exato` | `name.text` igual e `birthDate` igual |
| `normalizado` | igual ao anterior depois de tirar acento, caixa, pontuação e as partículas da, de, do, das, dos |
| `aproximado` | mesma data (ou dia e mês trocados) e nome parecido: maior nota entre Jaro-Winkler e `token_set_ratio` do RapidFuzz, limiar 0,90 |
| `aproximado_mae` | o anterior, mas recusa o par se os dois têm CNS diferente ou se os dois têm nome de mãe com nota abaixo de 0,85 |
| `cns_mais_regra` | CNS quando os dois lados têm; senão, `aproximado_mae` |

## Resultado (results/saida.txt)

| regra | achadas (de 135) | fusões erradas |
|---|---:|---:|
| cns | 51 | 0 |
| exato | 15 | 10 |
| normalizado | 45 | 10 |
| aproximado | 120 | 10 |
| aproximado_mae | 120 | 1 |
| cns_mais_regra | 125 | 1 |

Por tipo de variação (15 cada), `aproximado` achou 15 em 8 tipos e 0 no `dia_digitado_errado`, porque a regra só compara quem tem a mesma data ou a data com dia e mês trocados. O `normalizado` achou só `igual`, `sem_acento` e `sem_particula`.

A fusão errada que sobra no `cns_mais_regra` é um homônimo com a mesma data em que o hospital não tinha o nome da mãe e a UBS não tinha o CNS: nenhum freio disponível.

O limiar 0,90 foi fixado antes de rodar. A varredura em `saida.txt` mostra que, de 0,80 a 0,92, nada muda; em 0,95 o `cns_mais_regra` cai pra 124 e em 0,98 pra 116, com a mesma fusão errada.

## Limites honestos

- As 9 variações e as proporções de CNS e de nome da mãe preenchidos foram escolhidas por mim. Não são taxas de um cadastro real. A tabela mostra o comportamento de cada regra diante de cada tipo de erro, não a qualidade de um MPI de verdade.
- Cada registro do hospital tem no máximo uma variação. Na vida real, o mesmo registro pode ter sobrenome de casada e data errada ao mesmo tempo.
- A regra compara só quem tem a mesma data (ou dia e mês trocados). É isso que a deixa rápida e que a faz perder o dia digitado errado. Comparar todo mundo com todo mundo acharia mais e erraria mais; não medi.
- Não testei um MPI pronto nem a operação `Patient/$match` de um servidor (HAPI, Firely, Medplum). A spec do `$match` não define o algoritmo.
- O CNS é uma sequência aleatória de 15 dígitos que começa com 7, sem a verificação oficial. Na vida real, uma pessoa pode ter mais de um CNS, o que aqui não acontece.
- Dado 100% sintético. Os nomes saem de listas comuns no Brasil e não descrevem ninguém.

## Fonte

- FHIR R4, operação `$match` em Patient (MPI): https://hl7.org/fhir/R4/patient-operation-match.html ("The generic $match operation does not specify any particular algorithm").
- FHIR R4, recurso Patient (`link` com `replaced-by`, `replaces`, `refer`, `seealso`): https://hl7.org/fhir/R4/patient.html
- Extensão `patient-mothersMaidenName`: https://hl7.org/fhir/R4/extension-patient-mothersmaidenname.html
- RapidFuzz 4.0.1, licença MIT: https://pypi.org/project/rapidfuzz/4.0.1/ · documentação: https://rapidfuzz.github.io/RapidFuzz/

Licença MIT (a do repositório). Demo do repositório de pesquisa do NursIA (PPGINFOS/UFSC, bolsa FAPESC).
