<div align="center">

# 🧪 NursIA Research Lab

### _A collection of clinical AI + FHIR demos from ongoing research at UFSC_

<br>

[![FHIR R4](https://img.shields.io/badge/FHIR-R4-blue?style=for-the-badge)](https://hl7.org/fhir/)
[![Ollama](https://img.shields.io/badge/Ollama-Local-black?style=for-the-badge&logo=meta)](https://ollama.com)
[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)](LICENSE)
[![UFSC](https://img.shields.io/badge/UFSC-PPGINFOS-0047AB?style=for-the-badge)](https://ppginfos.ufsc.br)

<br>

**Open clinical AI + FHIR demonstrations from the NursIA project — clinical simulation with AI for healthcare students and professionals.**

**Demonstrações abertas de IA clínica + FHIR do projeto NursIA — simulação clínica com IA para estudantes e profissionais de saúde.**

<br>

[🇬🇧 English](docs/README.en.md) · [🇧🇷 Português](docs/README.pt.md) · [🇪🇸 Español](docs/README.es.md) · [🇮🇹 Italiano](docs/README.it.md)

</div>

---

## 🎯 What's here / O que tem aqui

| Demo | What it shows / O que mostra |
|------|------------------------------|
| [01-fhir-ollama-local](demos/01-fhir-ollama-local/) | Full local pipeline: HAPI FHIR + Synthea + Ollama · Pipeline local completo |
| [02-clinical-ai-tutor](demos/02-clinical-ai-tutor/) | Response mode vs. Tutor mode · IA que pergunta em vez de responder |
| [03-everything-fhir](demos/03-everything-fhir/) | `$everything` FHIR → LLM context · Histórico completo numa chamada |
| [04-presidio-br](demos/04-presidio-br/) | Presidio + CPF/CNS recognizers, measured · Anonimização em português com dígito verificador |
| [05-mcp-scopes-smart-on-fhir](demos/05-mcp-scopes-smart-on-fhir/) | MCP scopes per tool, mapped to SMART on FHIR. A read-only token gets HTTP 403 with scope= on create_observation; the per-tool gate is 36 lines the SDK 1.27.0 does not ship. |
| [06-anonimizacao-pt](demos/06-anonimizacao-pt/) | Four anonymizers on the same 200 synthetic Portuguese notes: default Presidio leaks a CPF/CNS in 200/200, Presidio + presidio-br and a local Qwen3.8 27B in 0/200, a local Phi-4 14B in 4/200 because it rewrites the number it found · Quanto dado pessoal cada sistema deixa passar |
| [07-docling-laudo-rag](demos/07-docling-laudo-rag/) | Synthetic lab report (DOCX, XLSX, MD) to one RAG chunk per test with Docling 2.135.0, no model download: same 3 of 6 tests flagged in all formats, and a naive `float()` reads 7.850 as 7.85 · Laudo vira chunk de RAG, sem baixar modelo |
| [08-hl7gen-hl7v2-fhir](demos/08-hl7gen-hl7v2-fhir/) | hl7gen 0.2.0 on synthetic HL7 v2: 185 message types pass the validator, 8 convert to FHIR, and a CPF/CNS in PID-3 never reaches the Patient · HL7 v2 sintético vira FHIR, e o conversor descarta o CPF |
| [09-datafog-pii-pt](demos/09-datafog-pii-pt/) | DataFog 4.9.0 (regex engine) on the same 200 synthetic Portuguese notes: 26/26 emails covered, 8/133 CPFs (all mislabeled as phone) and 0/120 CNS, so 196 of 200 notes still hold a full CPF or CNS after `redact()` · O que a camada regex do DataFog pega em nota clínica em português |
| [10-pyomop-fhir-omop](demos/10-pyomop-fhir-omop/) | pyomop 6.4.0 loads 60 synthetic FHIR patients into OMOP CDM 5.4: source values arrive intact and no CPF/CNS/name reaches any table, but every clinical `concept_id` is 0 without an Athena vocabulary and 0 of 390 clinical rows link to their visit · FHIR sintético vira OMOP, e o `concept_id` fica em zero |
| [11-healthchain-validacao-fhir](demos/11-healthchain-validacao-fhir/) | HealthChain 0.16.1 `validate_resource()` on 240 synthetic FHIR resources: it rejects 80 of 80 structural defects and 0 of 100 content defects (invented LOINC code, non-UCUM unit, broken reference, CPF with a bad check digit), with 0 false positives · O que o validador do HealthChain pega em FHIR, e o que deixa passar |
| [12-phoenix-auth-padrao](demos/12-phoenix-auth-padrao/) | Phoenix 21.0.0 "auth on by default" measured in 4 setups: on the default 127.0.0.1, 4/4 unauthenticated calls return 200 and a synthetic API key in the prompt comes back in the spans; on 0.0.0.0 the same calls return 401 and admin/admin login returns 403; `PHOENIX_ENABLE_AUTH=false` opens it again · Painel de trace de LLM pede senha? Só fora do loopback |
| [13-mcp-skill-api-contexto](demos/13-mcp-skill-api-contexto/) | Same 4 tools (CPF/CNS validate, mask, count) as an MCP server, as hand-written API tool definitions and as an Agent Skill, no model called: MCP costs 275 tokens per request, API 223, an idle Skill 60 and 372 once used (tiktoken o200k_base); the 52-token MCP overhead is Pydantic `title` fields · Quanto contexto a mesma ferramenta ocupa em cada via |
| [14-llm-chave-endpoint](demos/14-llm-chave-endpoint/) | `llm` 0.37.1 vs 0.37.2 on 5 scenarios against a fake OpenAI-compatible endpoint on 127.0.0.1 with a canary key: 0.37.1 sent the OpenAI key to the third-party `api_base` in 3 of 5 (all exiting 0), 0.37.2 in 0 of 5 (GHSA-v9h7-jj4g-f862, GHSA-r639-rr7r-x72w) · A chave da OpenAI indo pra endpoint de terceiro, e a correção
| [15-firely-validacao-fhir](demos/15-firely-validacao-fhir/) | Firely Validator 3.6.0 (.NET 8, Hl7.Fhir.R4B 6.8.0) on the same 240 synthetic FHIR resources as demo 11: 120 of 180 defects rejected (HealthChain: 80), 80/80 structural and 40/100 content, but only 20 for the planted reason (obs-6); the other 20 caught a non-UUID `urn:uuid:` in my own fixture, and with valid UUIDs the dangling reference is flagged in 0/20 · O validador da Firely nos mesmos 240 recursos, e o erro que ele achou no meu gabarito
| [16-mcp-servidor-csharp](demos/16-mcp-servidor-csharp/) | The same 4 tools as demo 13 on a C# MCP server (official SDK `ModelContextProtocol.AspNetCore` 2.4.0, .NET 8, HTTP on 127.0.0.1): `tools/list` costs 223 tokens per request vs 275 for the Python SDK (no `title` fields), but no header, a made-up token and a foreign `Origin` all got 200, 500 of 500 calls got through with 0 HTTP 429, and the default log has no caller or arguments · Servidor MCP em C#: o que o SDK faz e o que fica com você |
| [17-pth-venv-sem-import](demos/17-pth-venv-sem-import/) | What a fresh venv runs before your code: Python executes `import` lines from `.pth` files at startup. In clean venvs (3.11, 3.12, 3.13) 5 common AI packages added 0 `.pth`; the only executable one was setuptools' `distutils-precedence.pth`. A harmless marker `.pth` ran on `python -c pass` with no flag, `-I`, `-s`, `-E` and `pip --version`; only `-S` stopped it (and broke `import openai`) · O .pth que roda sem você importar nada |
| [18-deid-dicom-cpf](demos/18-deid-dicom-cpf/) | deid 0.4.13 (pydicom 3.0.2) on 60 synthetic DICOM files with fake Brazilian IDs: the default recipe strips patient name, ID, birth date, address and phone in 60/60, but 47/60 still carry a full CPF or CNS in free text or a private tag; `remove_private=True` leaves 36/60, a 7-rule extra recipe 0/60, and the default also deletes the instance UIDs · O deid limpa um DICOM brasileiro? |
| [19-hl7apy-validacao-v2](demos/19-hl7apy-validacao-v2/) | hl7apy 1.3.5 on 240 synthetic HL7 v2.5 ADT^A01 messages (40 valid, 200 with one planted defect): the default TOLERANT level rejects 60/200, STRICT 100/200 (100/120 structural, 0/80 content: bad CPF check digit, invalid CNS, sex code outside table 0001, future birth date); PV1-before-PID passes both and STRICT silently reorders it; a 21-line `regras_br()` catches the other 100 with 0/40 false positives · O que o hl7apy pega em HL7 v2, e o que deixa passar |
| [20-cpf-hash-reversivel](demos/20-cpf-hash-reversivel/) | Hashing a CPF is not pseudonymization: only 10^9 valid CPFs exist, so plain `sha256(cpf)` over 1,000 synthetic CPFs was fully reversed (1,000/1,000) by enumerating all 10^9 candidates in 147.0 s on 4 cores with Python's standard library; a fixed salt stored with the table changed nothing; HMAC-SHA256 with the key kept elsewhere reversed 0 with a wrong key; scrypt (n=2^14) costs 37.17 ms per hash · Hash de CPF não é pseudonimização |
| [21-mcp-fhir-tool-enxuta](demos/21-mcp-fhir-tool-enxuta/) | C# MCP server (SDK 2.4.0) over one synthetic FHIR R4 Bundle, two tool designs, 10 questions answered by code: raw FHIR-proxy tools and lean tools both got 10/10, but raw results cost 3,870 tokens (o200k_base) vs 257, carried CPF and CNS in 2/10 answers and the patient name in 10/10 (`subject.display` in every Observation), lean ones 0; lean tool definitions cost 255 tokens vs 207 · Tool MCP de FHIR crua ou enxuta: tokens e identificadores que vão pro modelo |
| [22-chunking-rag-cpf](demos/22-chunking-rag-cpf/) | Where the PII redactor sits in a RAG pipeline: langchain-text-splitters 1.2.0 on 500 synthetic nursing notes with one CPF each; redacting per chunk after a fixed 200-character split missed 30 cut CPFs, 18 rebuildable in full by joining two neighbouring chunks; a 40-character overlap left 57 with a 3+ digit fragment; TokenTextSplitter (cl100k, 64) 33 cut, 19 rebuildable; RecursiveCharacterTextSplitter cut none; redacting before splitting: 0 in all 6 configurations · Chunking de RAG e CPF: o redator antes ou depois do splitter |
| [23-maf-resposta-parcial](demos/23-maf-resposta-parcial/) | Microsoft Agent Framework .NET 1.29.0, `PersistPartialMessagesOnCancellation`, with a deterministic fake `IChatClient` streaming 120 words and the caller cancelling at update 40: default (off) keeps 0 messages in the session history, not even the user question; on keeps 2 (question + 40 words, tagged as partial); the per-run option overrides the agent one; no effect on non-streaming runs or on breaking the loop without cancelling; in a run with a tool call the tool ran after cancellation was requested · O que fica no histórico quando o streaming é cancelado |
| [24-docling-formulario-campos](demos/24-docling-formulario-campos/) | Docling 2.157.0 keying AcroForm widgets to printed labels on a synthetic 28-field nursing admission form (CPU, OCR off): the new default `classifier` got 27/28 labels right, `geometric` 22/28 with 3 fields left without a key; the gap is in labels below the field (0/2 vs 2/2), dot leaders and labels packed next to a neighbour; both miss the third column of a 3-shift grid; about 0.9 to 1 s per page in both modes · Rótulo de cada campo de formulário PDF com o Docling |
| [25-fhir-status-agente](demos/25-fhir-status-agente/) | A one-line FHIR status hint for an agent, small local models: on 30 synthetic FHIR R4 charts with 4 matched variants each (Encounter finished, cancelled, unknown, absent), the hint "a completed visit is status 'finished'" changed 4 of 120 answers from Qwen2.5-1.5B-Instruct (2 became correct, 49 to 51) and 0 of 120 from Qwen2.5-0.5B-Instruct; the 1.5B never answered insufficient evidence (0/60) and said yes to an `unknown` visit for 11 of 30 patients (9 with the hint); the 0.5B said insufficient evidence to all 120 · Dica de status FHIR pro agente num modelo local |
| [26-fhir-r4-modelo-r5](demos/26-fhir-r4-modelo-r5/) | FHIR R4 read through `fhir.resources` 8.4.0, whose default import is R5 since 7.0.0: of 200 valid synthetic R4 resources (10 types x 20) the default import rejected 97 (Encounter and MedicationRequest 0/20, Patient and Observation 20/20) with plain Pydantic errors; a 34-line minimal converter made 200/200 pass, but the R5 model still accepted the R4-only status `finished` in 8 of 20 Encounters, and even a made-up status · FHIR R4 no import padrão do fhir.resources, que é R5 |
| [27-tokens-pt-en](demos/27-tokens-pt-en/) | Does Portuguese really cost more tokens? 6 parallel synthetic PT-BR/EN texts from a nursing education simulator (system prompt, student question, two nursing notes, FHIR JSON, SQL) counted in `cl100k_base`, `o200k_base` (tiktoken 0.14.0) and the Qwen2.5 tokenizer: free text took 1.38x / 1.18x / 1.36x the English tokens, JSON and SQL 1.06x to 1.08x; moving to `o200k_base` cut 11.1% of the Portuguese tokens and 1.1% of the English ones · Português custa mesmo mais token? |
| [28-busca-estatica-pt](demos/28-busca-estatica-pt/) | Static embeddings from `model2vec` 0.13.0 vs BM25 on 40 synthetic PT-BR nursing notes, CPU only: with the clinical term in the query all methods put the right note first (BM25 39/40, others 40/40); with lay-language queries (29 of 40 share no content word with the note) top-1 was BM25 6/40, `shimmer-multilingual` (sparse) 12/40, `blink-multilingual-64M` (dense) 15/40, BM25 + dense RRF hybrid 13/40; 2 ms to encode 120 texts, 301 MB of models on disk · Busca sem GPU em português: model2vec contra BM25 |
| [29-json-reparado-calado](demos/29-json-reparado-calado/) | Repairing broken LLM JSON with `json_repair` 0.64.10 on 200 synthetic outputs for a PT-BR nursing vital-signs form (20 valid, 180 with one of 9 common defects), validated with Pydantic: plain `json.loads` 20/200 correct, `json_repair` 160/200 but 9 truncated outputs silently became valid records with the nursing note cut mid-word, `strict=True` 120/200 with the same 9 silent errors; a simple guard (no closing brace = cut, ask again) kept 160 correct and 0 silent · JSON quebrado de LLM: o conserto que passa calado |
| [30-embedding-negacao](demos/30-embedding-negacao/) | Do sentence embeddings see "not"? 30 synthetic PT-BR nursing findings, each as statement, paraphrase and negation, plus 15 same-words swapped-role pairs, on `blink-multilingual-64M` (static), `paraphrase-multilingual-MiniLM-L12-v2` and `multilingual-e5-small`, CPU only: the negation was closer to the original than the paraphrase in 27/30, 20/30 and 27/30; in a 60-sentence index the top hit was the finding's own negation in 27, 14 and 27 of 30; swapped-role pairs scored above 0.85 in 15/15 on all three; with e5-small, 17/30 unrelated pairs also passed 0.85 · O embedding enxerga o "não"? |
| [31-mcp-saida-texto-cru](demos/31-mcp-saida-texto-cru/) | MCP Python SDK 2.4.0, tool annotated `-> SinaisVitais`: when the function returns a plain `dict`, `structured_content` is validated and cleaned by Pydantic, but the text `content` is serialized from the raw dict. On 120 synthetic vital-sign readings (11 defect types), text and structured content disagreed in 20 of 40 successful calls, and two fields outside the schema (synthetic name, free-text note) reached the text in 10; returning the validated model instance: 0 of 40 · Tool MCP: o texto que vai pro modelo não passa pelo schema |
| [32-paciente-duplicado-fhir](demos/32-paciente-duplicado-fhir/) | Patient matching across two synthetic FHIR R4 registries (primary care unit, 200 Patient; hospital, 225) sharing 135 people with 9 name or birth-date variations: exact name + birth date found 15 of 135 and merged all 10 same-name, same-birth-date pairs of different people; fuzzy name (RapidFuzz 4.0.1) + birth date found 120 with the same 10 wrong merges; mother's name and synthetic CNS as a brake cut them to 1, and CNS first reached 125 of 135 · Paciente duplicado entre sistemas FHIR: o que cada regra acha e funde errado |
| [33-atencao-pronome-pt](demos/33-atencao-pronome-pt/) | Where does the pronoun look? Attention weights from "ele"/"ela" to two candidate nouns in synthetic PT-BR nursing sentences, every layer and head of `distilbert-base-multilingual-cased` and `xlm-roberta-base`, CPU only: when grammatical gender decides, the best head got 19/20 and 20/20; when meaning decides (20 same-gender twin pairs), a head selected on pairs 1-10 got 11/20 and 13/20 on pairs 11-20 (chance: 10), and the most responsive head switched nouns in 8/20 and 10/20 pairs; in GPT-2 small, swapping "tired" for "dirty" changed the weights of "it" by 0.000000 · Pra onde o pronome olha? Atenção do Transformer em português |
| [34-agentest-sucesso-pt](demos/34-agentest-sucesso-pt/) | Does agentest catch a false "done" in Portuguese? `agentest-ai` 3.11.0 flags unearned success claims (T1-018) with word lists, including a Portuguese one. On 60 synthetic false "done" replies from a nursing assistant (the tool never ran): nursing verbs caught 0/30 in PT and 0/30 in EN; commerce verbs with "foi" 10/10; short forms 2/10, and 0/10 ending in "no <place>", because PT "no" (in the) hits the English negation list; 1/20 honest replies flagged; offline, no LLM · O agente disse "feito" e o agentest acreditou? |

Each demo has its own multilingual README inside `demos/<demo>/docs/`.

Cada demo tem seu próprio README multilíngue dentro de `demos/<demo>/docs/`.

---

## 🏥 The project / O projeto

**NursIA** is a clinical simulation platform with AI built as part of my master's research at UFSC (Universidade Federal de Santa Catarina), inside the [PPGINFOS](https://ppginfos.ufsc.br) program.

Supervised by **Profa. Dra. Grace Marcon Dal Sasso** (national reference in health informatics, leads the FAPESC macroproject). Co-researched with **Brunna Cardozo** (nurse, responsible for clinical and pedagogical methodology). In partnership with **ESEP Porto + VirtualCare** (creators of the E4 Nursing platform that forms the pedagogical base for NursIA).

**NursIA** é uma plataforma de simulação clínica com IA desenvolvida como parte do meu mestrado na UFSC, dentro do programa PPGINFOS. Orientação da Profa. Dra. Grace Marcon Dal Sasso, co-pesquisa com Brunna Cardozo, em parceria com ESEP Porto + VirtualCare, dentro do macroprojeto financiado pela FAPESC.

The demos in this repository are public artifacts of that research.

As demos deste repositório são artefatos públicos dessa pesquisa.

---

## 🚀 Quickstart (shared stack / stack compartilhada)

All demos share one local stack: **HAPI FHIR + Synthea + Ollama**, via root [`docker-compose.yml`](docker-compose.yml).

Todas as demos compartilham uma stack local: **HAPI FHIR + Synthea + Ollama**, via [`docker-compose.yml`](docker-compose.yml) na raiz.

```bash
git clone https://github.com/rogeriorrodrigues/nursia-research-lab.git
cd nursia-research-lab
```

### Option A — Podman (recommended / recomendado)

```bash
podman-compose up -d
podman exec -it $(podman ps -q -f name=ollama) ollama pull llama3.2:3b
```

> **macOS:** Podman requires a VM. Run `podman machine init` (first time) and `podman machine start` before `podman-compose up`.
>
> **macOS:** O Podman precisa de uma VM. Rode `podman machine init` (primeira vez) e `podman machine start` antes do `podman-compose up`.

### Option B — Docker

```bash
docker compose up -d
docker exec -it $(docker ps -q -f name=ollama) ollama pull llama3.2:3b
```

### Then run any demo / Depois rode qualquer demo

```bash
cd demos/01-fhir-ollama-local && python3 fhir_ollama_demo.py
# or / ou
cd demos/02-clinical-ai-tutor && python3 demo_tutor_vs_resposta_lite.py
# or / ou
cd demos/03-everything-fhir && python3 criar_paciente_teste.py && python3 demo_everything_fhir.py <patient_id>
# or / ou (no FHIR/Ollama needed · não precisa de FHIR/Ollama)
cd demos/04-presidio-br && pip install -r requirements.txt && python3 -m spacy download pt_core_news_sm && python3 demo_presidio_br.py
```

**Service ports / Portas dos serviços:**

| Service | Host port | Container port |
|---------|-----------|----------------|
| HAPI FHIR | `8082` | `8080` |
| Ollama | `11435` | `11434` |

---

## 🛠️ Stack overview

| Component | Role | License |
|-----------|------|---------|
| [HAPI FHIR](https://github.com/hapifhir/hapi-fhir-jpaserver-starter) | Clinical data server (FHIR R4) | Apache 2.0 |
| [Ollama](https://ollama.com) | Local LLM runtime | MIT |
| [llama3.2:3b](https://ollama.com/library/llama3.2) | Language model (lightweight) | Meta License |
| [Synthea](https://synthetichealth.github.io/synthea/) | Synthetic patient generator | Apache 2.0 |
| [Presidio](https://github.com/data-privacy-stack/presidio) | PII detection and anonymization (demo 04) | MIT |
| [Python](https://python.org) | Demo orchestration | PSF |
| [Podman](https://podman.io) / [Docker](https://docker.com) | Container runtime | Apache 2.0 / Apache 2.0 |

---

## 🗺️ Roadmap

See [`roadmap.md`](roadmap.md) for the consolidated research roadmap.

Veja [`roadmap.md`](roadmap.md) para o roadmap consolidado da pesquisa.

---

## 👨‍💻 Author / Autor

**Rogério Rodrigues** — Azure MVP · UFSC Health Informatics Researcher · Professor USP/FIAP

Contact via [LinkedIn](https://linkedin.com/in/rogeriorrodrigues)

---

<div align="center">

⭐ Star if useful / Dá uma estrela se for útil!

Made in Mato with ☕ from a sítio in Santa Catarina, Brazil

</div>
