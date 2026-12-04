# 21 · Servidor MCP de FHIR em C#: tool crua ou tool enxuta?

Um servidor MCP em C# (`ModelContextProtocol.AspNetCore` 2.4.0, .NET 8) expõe o mesmo Bundle FHIR R4 sintético de dois jeitos. As tools **cruas** são um proxy de FHIR: devolvem o `Patient` inteiro ou um `Bundle` searchset com as `Observation` e `Condition` completas. As tools **enxutas** respondem a pergunta e devolvem só o campo que importa, sem nome nem documento. Um script em Python faz 10 perguntas aos dois jeitos e mede o que cada resposta entregaria ao modelo.

Resultado: as duas formas acertaram **10 de 10** perguntas. As respostas cruas somaram **3.870 tokens** (tiktoken `o200k_base`); as enxutas, **257**, cerca de 15 vezes menos. O CPF e o CNS foram junto em **2 de 10** respostas cruas, o nome do paciente em **10 de 10** (o `subject.display` vem em cada `Observation`), e em **0 de 10** respostas enxutas. A conta não é de graça: as definições das 3 tools enxutas custam **255** tokens contra **207** das cruas.

*English: A C# MCP server (official SDK 2.4.0, .NET 8, HTTP on 127.0.0.1) exposes the same synthetic FHIR R4 Bundle (20 patients, 269 Observations, 38 Conditions) through two tool designs: "raw" FHIR-proxy tools that return full resources and searchset Bundles, and "lean" tools that return only the fields that answer the question. Ten questions, answered by code (no LLM), with the answer key read straight from the Bundle: both designs got 10/10 right. Raw tool results added up to 3,870 tokens (o200k_base), lean ones to 257. Raw results carried the CPF and CNS (Brazilian taxpayer and health card numbers, synthetic here) in 2/10 answers and the patient's name in 10/10, because every Observation repeats `subject.display`; lean results carried none. Trade-off: the lean tool definitions cost 255 tokens vs 207. An unfiltered raw Observation search for one patient returned 12 resources and 2,138 tokens.*

Artigo: https://rogerio.eti.br/mcp-fhir-tool-crua-enxuta/

## Como rodar (3 comandos)

Precisa do .NET 8 SDK e de Python 3.11+. Clone o repositório e entre em `demos/21-mcp-fhir-tool-enxuta`.

```bash
dotnet build -c Release src                       # restaura o ModelContextProtocol.AspNetCore 2.4.0 do NuGet
pip install -r requirements.txt && python3 gera_bundle.py
python3 demo.py && python3 -m pytest tests -q -s  # sobe o servidor, mede, grava results/ e confere
```

CPU, sem GPU, sem chave de API, sem conta. O `demo.py` sobe o servidor em `http://127.0.0.1:5091/mcp`, fala JSON-RPC cru com ele (sem SDK de cliente) e derruba no fim. Na primeira execução o tiktoken baixa os arquivos `o200k_base` e `cl100k_base` e confere o hash deles. Na máquina onde rodei, o endereço de download estava bloqueado; usei os mesmos arquivos que vêm dentro do pacote `litellm` 1.112.1 (pasta `litellm_core_utils/tokenizers`), apontando `TIKTOKEN_CACHE_DIR` pra eles. O tiktoken conferiu o SHA-256 nos dois casos.

## O que tem aqui

- `gera_bundle.py`: Bundle FHIR R4 com 20 pacientes, 269 `Observation` (glicose em jejum, HbA1c, pressão sistólica, peso, com LOINC e UCUM) e 38 `Condition` (SNOMED CT). Semente fixa (21).
- `src/FhirCru.cs`: `fhir_ler_patient`, `fhir_buscar_observation`, `fhir_buscar_condition`. Fazem o que um proxy de `GET Patient/{id}` e `GET Observation?subject=...&code=...` faria.
- `src/FhirEnxuto.cs`: `paciente_resumo` (idade e sexo), `ultimas_medidas` (data, valor e unidade das n medidas mais recentes de um LOINC) e `condicoes` (SNOMED, nome, início; ativas ou todas).
- `demo.py`: as 10 perguntas, o gabarito lido direto do Bundle (sem passar pelo servidor), as duas chamadas por pergunta e a contagem de tokens e identificadores em cada resposta.

O coração da tool enxuta é isto:

```csharp
var medidas = Dados.DoPaciente("Observation", paciente)
    .Where(o => Dados.TemCodigo(o, loinc))
    .OrderByDescending(o => (string?)o["effectiveDateTime"])
    .Take(Math.Clamp(n, 1, 10))
    .Select(o => new
    {
        data = (string?)o["effectiveDateTime"],
        valor = (double?)o["valueQuantity"]?["value"],
        unidade = (string?)o["valueQuantity"]?["unit"],
    });
```

## Resultado (results/saida.txt)

| nº | pergunta | tokens cru | tokens enxuta | CPF cru / enxuta |
|---:|---|---:|---:|:---:|
| 1 | Quantos anos tem pac-01? | 263 | 17 | 1 / 0 |
| 2 | Qual o sexo de pac-02? | 265 | 17 | 1 / 0 |
| 3 | Última HbA1c de pac-03 | 898 | 23 | 0 / 0 |
| 4 | Última pressão sistólica de pac-03 | 746 | 26 | 0 / 0 |
| 5 | Peso mais recente de pac-04 | 358 | 23 | 0 / 0 |
| 6 | pac-03 tem diabetes tipo 2 ativo? | 190 | 34 | 0 / 0 |
| 7 | pac-01 tem diabetes tipo 2 ativo? | 203 | 1 | 0 / 0 |
| 8 | Desde quando pac-02 tem hipertensão? | 186 | 32 | 0 / 0 |
| 9 | A glicose de pac-05 subiu entre as duas últimas? | 558 | 47 | 0 / 0 |
| 10 | pac-01 já teve sinusite? | 203 | 37 | 0 / 0 |
| | **total** | **3.870** | **257** | **2 / 0** |

| o que mediu | cru | enxuta |
|---|---:|---:|
| respostas certas | 10 de 10 | 10 de 10 |
| tokens nas 10 respostas, `o200k_base` / `cl100k_base` | 3.870 / 3.818 | 257 / 262 |
| respostas com CPF e CNS | 2 de 10 | 0 de 10 |
| respostas com o nome do paciente | 10 de 10 | 0 de 10 |
| ocorrências nas 10 respostas: nome · data de nascimento · telefone · endereço | 20 · 4 · 2 · 2 | 0 · 0 · 0 · 0 |
| definições das 3 tools (`tools/list`, `o200k_base`) | 207 | 255 |
| busca crua de `Observation` sem filtro de código (pac-01) | 12 recursos, 2.138 tokens | não se aplica |
| do processo subir até a 1ª resposta | 447 ms | |

A pergunta 7 custou 1 token na enxuta porque a resposta é `[]`: pac-01 não tem condição ativa. Os exemplos de resposta crua e enxuta pro pac-01 estão em `results/exemplo_cru_pac-01.json` e `results/exemplo_enxuta_pac-01.json`; tudo por pergunta, em `results/resultado.json`.

## Limites honestos

- **Não tem modelo no meio.** Quem lê a resposta da tool é código Python que sabe onde está o campo. A demo mede o que chega ao contexto, não se um LLM acertaria. Com recurso cru, o modelo ainda precisa achar o campo certo e fazer conta de data; isso não foi testado.
- **O dado não é do Synthea.** O plano era usar pacientes do Synthea; rodar o `.jar` não foi permitido no ambiente desta execução. O Bundle é gerado pelo `gera_bundle.py`, mais simples que um Bundle do Synthea (sem `Encounter`, sem `extension`, narrativa curta). Com recursos reais de servidor FHIR, a diferença de tokens tende a crescer, mas isso não foi medido aqui.
- **A tool enxuta só responde o que foi desenhada pra responder.** Pergunta nova (exame que não é um LOINC conhecido, alergia, medicação) pede tool nova. A crua responde qualquer coisa que o FHIR tenha.
- **Tool enxuta não substitui controle de acesso.** Ela reduz o que vai pro modelo; quem pode chamar o servidor e pra qual paciente continua sendo problema de autenticação, escopo e log de auditoria (ver a [demo 16](../16-mcp-servidor-csharp/) e a [demo 05](../05-mcp-scopes-smart-on-fhir/)).
- **Não é o tokenizador do Claude.** tiktoken `o200k_base` e `cl100k_base` servem pra comparar as duas formas entre si.
- **Data de referência fixa** (01/12/2026) no servidor e no gabarito, pra idade bater entre execuções.
- Todo dado é sintético: nome com sobrenome "Sintetico", CPF e CNS válidos por algoritmo e marcados como sintéticos no próprio recurso, telefone com DDD 00, endereço "Rua Ficticia". Sexo sorteado sem relação com o nome.

## Fonte

- SDK C# do MCP, `ModelContextProtocol.AspNetCore` 2.4.0, licença Apache-2.0: https://github.com/modelcontextprotocol/csharp-sdk · https://www.nuget.org/packages/ModelContextProtocol.AspNetCore/2.4.0
- HL7 FHIR R4 (4.0.1): https://hl7.org/fhir/R4/ · `Observation.subject`: https://hl7.org/fhir/R4/observation.html
- tiktoken 0.14.0, licença MIT: https://github.com/openai/tiktoken
- Versões desta execução: `results/versoes.txt`.

NursIA é pesquisa do PPGINFOS/UFSC, com bolsa FAPESC. Licença MIT, como o resto do repositório.
