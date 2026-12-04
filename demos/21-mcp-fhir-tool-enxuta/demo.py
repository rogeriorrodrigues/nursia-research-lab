"""Mesmo Bundle FHIR sintético, duas formas de tool MCP, 10 perguntas.

Sobe o servidor C# de src/ (SDK MCP 2.4.0) em 127.0.0.1, fala JSON-RPC cru com
ele e, pra cada pergunta, chama a tool "crua" (proxy de FHIR, recurso inteiro)
e a "enxuta" (só o campo que responde). Mede o que cada resposta entregaria
ao modelo: tokens, se a resposta está lá e quantos identificadores pessoais
(CPF, CNS, nome, telefone, endereço) vão junto. O gabarito sai do Bundle,
lido direto, sem passar pelo servidor.

Não chama modelo nenhum: quem lê a resposta da tool é código Python.
Dado 100% sintético (gera_bundle.py).
"""
import json
import subprocess
import time
from datetime import date
from pathlib import Path

import httpx
import tiktoken

AQUI = Path(__file__).parent
RESULTS = AQUI / "results"
BUNDLE = AQUI / "dados" / "bundle.json"
DLL = AQUI / "src" / "bin" / "Release" / "net8.0" / "ServidorFhirMcp.dll"
URL = "http://127.0.0.1:5091/mcp"
HOJE = date(2026, 12, 1)
HDR = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
ENC = {e: tiktoken.get_encoding(e) for e in ("o200k_base", "cl100k_base")}
CRUAS = ["fhir_ler_patient", "fhir_buscar_observation", "fhir_buscar_condition"]
ENXUTAS = ["paciente_resumo", "ultimas_medidas", "condicoes"]


def js(o):
    return json.dumps(o, ensure_ascii=False, separators=(",", ":"))


def tokens(texto):
    return {e: len(enc.encode(texto)) for e, enc in ENC.items()}


def ler(r):
    if r.headers.get("content-type", "").startswith("text/event-stream"):
        dados = [l[5:].strip() for l in r.text.splitlines() if l.startswith("data:")]
        return json.loads(dados[-1]) if dados else None
    return r.json() if r.text else None


class Sessao:
    def __init__(self, cli):
        self.cli, self.sid, self.n = cli, None, 0

    def post(self, metodo, params=None, notificacao=False):
        corpo = {"jsonrpc": "2.0", "method": metodo}
        if params is not None:
            corpo["params"] = params
        if not notificacao:
            self.n += 1
            corpo["id"] = self.n
        h = dict(HDR)
        if self.sid:
            h["Mcp-Session-Id"] = self.sid
        r = self.cli.post(URL, headers=h, content=js(corpo))
        self.sid = r.headers.get("mcp-session-id", self.sid)
        return ler(r)

    def abrir(self):
        self.post("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                                 "clientInfo": {"name": "demo21", "version": "1"}})
        self.post("notifications/initialized", notificacao=True)

    def tool(self, nome, **args):
        r = self.post("tools/call", {"name": nome, "arguments": args})["result"]
        return r["content"][0]["text"]


# ---------- gabarito: lido direto do Bundle, sem o servidor ----------
def carregar():
    recursos = [e["resource"] for e in json.loads(BUNDLE.read_text(encoding="utf-8"))["entry"]]
    pac = {r["id"]: r for r in recursos if r["resourceType"] == "Patient"}
    obs = [r for r in recursos if r["resourceType"] == "Observation"]
    cond = [r for r in recursos if r["resourceType"] == "Condition"]
    return pac, obs, cond


def idade(nasc):
    n = date.fromisoformat(nasc)
    return HOJE.year - n.year - ((HOJE.month, HOJE.day) < (n.month, n.day))


def medidas(obs, pid, loinc):
    m = [o for o in obs if o["subject"]["reference"] == f"Patient/{pid}" and o["code"]["coding"][0]["code"] == loinc]
    return sorted(m, key=lambda o: o["effectiveDateTime"], reverse=True)


def conds(cond, pid):
    return [c for c in cond if c["subject"]["reference"] == f"Patient/{pid}"]


def ativa(c):
    return c["clinicalStatus"]["coding"][0]["code"] == "active"


def montar_perguntas(pac, obs, cond):
    """10 perguntas; os pacientes saem do Bundle por regra fixa, não à mão."""
    com_dm = next(p for p in pac if any(ativa(c) and c["code"]["coding"][0]["code"] == "44054006" for c in conds(cond, p)))
    sem_dm = next(p for p in pac if not any(c["code"]["coding"][0]["code"] == "44054006" for c in conds(cond, p)))
    com_has = next(p for p in pac if any(c["code"]["coding"][0]["code"] == "38341003" for c in conds(cond, p)))
    com_sin = next(p for p in pac if any(c["code"]["coding"][0]["code"] == "75498004" for c in conds(cond, p)))
    q = []

    def add(texto, pid, cru, enx, gabarito, ler_cru, ler_enx):
        q.append(dict(texto=texto, paciente=pid, cru=cru, enx=enx, gabarito=gabarito, ler_cru=ler_cru, ler_enx=ler_enx))

    p = "pac-01"
    add(f"Quantos anos tem {p}?", p, ("fhir_ler_patient", {"id": p}), ("paciente_resumo", {"id": p}),
        idade(pac[p]["birthDate"]), lambda t: idade(json.loads(t)["birthDate"]), lambda t: json.loads(t)["idade_anos"])
    p = "pac-02"
    add(f"Qual o sexo de {p}?", p, ("fhir_ler_patient", {"id": p}), ("paciente_resumo", {"id": p}),
        pac[p]["gender"], lambda t: json.loads(t)["gender"], lambda t: json.loads(t)["sexo"])

    def ultima(pid, loinc, texto):
        m = medidas(obs, pid, loinc)[0]
        gab = (m["effectiveDateTime"], m["valueQuantity"]["value"])

        def cru(t):
            e = max(json.loads(t)["entry"], key=lambda x: x["resource"]["effectiveDateTime"])["resource"]
            return (e["effectiveDateTime"], e["valueQuantity"]["value"])

        def enx(t):
            m0 = json.loads(t)[0]
            return (m0["data"], m0["valor"])

        add(texto, pid, ("fhir_buscar_observation", {"paciente": pid, "codigo": loinc}),
            ("ultimas_medidas", {"paciente": pid, "loinc": loinc}), gab, cru, enx)

    ultima(com_dm, "4548-4", f"Última HbA1c de {com_dm} (data e valor)?")
    ultima("pac-03", "8480-6", "Última pressão sistólica de pac-03 (data e valor)?")
    ultima("pac-04", "29463-7", "Peso mais recente de pac-04 (data e valor)?")

    def tem_ativa(pid, snomed, texto):
        gab = any(ativa(c) and c["code"]["coding"][0]["code"] == snomed for c in conds(cond, pid))
        add(texto, pid, ("fhir_buscar_condition", {"paciente": pid}), ("condicoes", {"paciente": pid}), gab,
            lambda t: any(e["resource"]["code"]["coding"][0]["code"] == snomed
                          and e["resource"]["clinicalStatus"]["coding"][0]["code"] == "active" for e in json.loads(t)["entry"]),
            lambda t: any(c["snomed"] == snomed for c in json.loads(t)))

    tem_ativa(com_dm, "44054006", f"{com_dm} tem diabetes tipo 2 ativo?")
    tem_ativa(sem_dm, "44054006", f"{sem_dm} tem diabetes tipo 2 ativo?")

    gab = min(c["onsetDateTime"] for c in conds(cond, com_has) if c["code"]["coding"][0]["code"] == "38341003")
    add(f"Desde quando {com_has} tem hipertensão?", com_has,
        ("fhir_buscar_condition", {"paciente": com_has}), ("condicoes", {"paciente": com_has}), gab,
        lambda t: next(e["resource"]["onsetDateTime"] for e in json.loads(t)["entry"]
                       if e["resource"]["code"]["coding"][0]["code"] == "38341003"),
        lambda t: next(c["desde"] for c in json.loads(t) if c["snomed"] == "38341003"))

    p = "pac-05"
    m = medidas(obs, p, "1558-6")
    add(f"A glicose de jejum de {p} subiu entre as duas últimas medidas?", p,
        ("fhir_buscar_observation", {"paciente": p, "codigo": "1558-6"}),
        ("ultimas_medidas", {"paciente": p, "loinc": "1558-6", "n": 2}),
        m[0]["valueQuantity"]["value"] > m[1]["valueQuantity"]["value"],
        lambda t: (lambda v: v[0] > v[1])([e["resource"]["valueQuantity"]["value"] for e in
                                           sorted(json.loads(t)["entry"], key=lambda x: x["resource"]["effectiveDateTime"], reverse=True)]),
        lambda t: json.loads(t)[0]["valor"] > json.loads(t)[1]["valor"])

    add(f"{com_sin} já teve sinusite?", com_sin,
        ("fhir_buscar_condition", {"paciente": com_sin}), ("condicoes", {"paciente": com_sin, "situacao": "todas"}),
        True,
        lambda t: any(e["resource"]["code"]["coding"][0]["code"] == "75498004" for e in json.loads(t)["entry"]),
        lambda t: any(c["snomed"] == "75498004" for c in json.loads(t)))
    return q


def identificadores(pac):
    """Strings que identificam cada paciente sintético."""
    out = {}
    for pid, p in pac.items():
        out[pid] = {
            "cpf": p["identifier"][0]["value"],
            "cns": p["identifier"][1]["value"],
            "nome": f'{p["name"][0]["given"][0]} Sintetico',
            "telefone": p["telecom"][0]["value"],
            "endereco": p["address"][0]["line"][0],
            "nascimento": p["birthDate"],
        }
    return out


def vazou(texto, ids):
    return {k: texto.count(v) for k, v in ids.items()}


def subir(log):
    t0 = time.perf_counter()
    proc = subprocess.Popen(["dotnet", str(DLL)], cwd=AQUI, stdout=log, stderr=subprocess.STDOUT)
    with httpx.Client(trust_env=False, timeout=2) as c:
        for _ in range(300):
            try:
                c.get(URL)
                return proc, (time.perf_counter() - t0) * 1000
            except httpx.TransportError:
                time.sleep(0.05)
    proc.kill()
    raise RuntimeError("servidor não subiu")


def main():
    RESULTS.mkdir(exist_ok=True)
    pac, obs, cond = carregar()
    perguntas = montar_perguntas(pac, obs, cond)
    ids = identificadores(pac)
    with open(RESULTS / "servidor.log", "w") as log:
        proc, partida = subir(log)
        try:
            with httpx.Client(trust_env=False, timeout=10) as cli:
                s = Sessao(cli)
                s.abrir()
                lista = s.post("tools/list", {})["result"]["tools"]
                defs = {t["name"]: {"name": t["name"], "description": t["description"], "input_schema": t["inputSchema"]} for t in lista}
                linhas = []
                for i, q in enumerate(perguntas, 1):
                    t_cru = s.tool(q["cru"][0], **q["cru"][1])
                    t_enx = s.tool(q["enx"][0], **q["enx"][1])
                    r_cru, r_enx = q["ler_cru"](t_cru), q["ler_enx"](t_enx)
                    gab = q["gabarito"]
                    if isinstance(gab, tuple):
                        r_cru, r_enx = tuple(r_cru), tuple(r_enx)
                    linhas.append({
                        "n": i, "pergunta": q["texto"], "gabarito": gab,
                        "cru": {"tool": q["cru"][0], "args": q["cru"][1], "resposta": r_cru, "certa": r_cru == gab,
                                "tokens": tokens(t_cru), "bytes": len(t_cru.encode()), "identificadores": vazou(t_cru, ids[q["paciente"]])},
                        "enxuta": {"tool": q["enx"][0], "args": q["enx"][1], "resposta": r_enx, "certa": r_enx == gab,
                                   "tokens": tokens(t_enx), "bytes": len(t_enx.encode()), "identificadores": vazou(t_enx, ids[q["paciente"]])},
                    })
                    if i == 1:
                        (RESULTS / "exemplo_cru_pac-01.json").write_text(json.dumps(json.loads(t_cru), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
                        (RESULTS / "exemplo_enxuta_pac-01.json").write_text(t_enx + "\n", encoding="utf-8")
                # Pior caso: o agente esquece o filtro de código na busca crua.
                sem_filtro = s.tool("fhir_buscar_observation", paciente="pac-01")
                sem_filtro_tok = tokens(sem_filtro)
                sem_filtro_n = json.loads(sem_filtro)["total"]
        finally:
            proc.terminate()
            proc.wait(timeout=10)
    (RESULTS / "servidor.log").unlink()

    soma = lambda lado, e: sum(l[lado]["tokens"][e] for l in linhas)
    soma_id = lambda lado, k: sum(l[lado]["identificadores"][k] for l in linhas)
    chaves = ["cpf", "cns", "nome", "telefone", "endereco", "nascimento"]
    out = {
        "bundle": {"Patient": len(pac), "Observation": len(obs), "Condition": len(cond)},
        "partida_ms": round(partida),
        "tools_list_tokens": {
            "cruas": tokens(js([defs[n] for n in CRUAS])),
            "enxutas": tokens(js([defs[n] for n in ENXUTAS])),
        },
        "certas": {"cru": sum(l["cru"]["certa"] for l in linhas), "enxuta": sum(l["enxuta"]["certa"] for l in linhas)},
        "tokens_total": {"cru": {e: soma("cru", e) for e in ENC}, "enxuta": {e: soma("enxuta", e) for e in ENC}},
        "identificadores_total": {"cru": {k: soma_id("cru", k) for k in chaves},
                                  "enxuta": {k: soma_id("enxuta", k) for k in chaves}},
        "perguntas_com_cpf": {"cru": sum(l["cru"]["identificadores"]["cpf"] > 0 for l in linhas),
                              "enxuta": sum(l["enxuta"]["identificadores"]["cpf"] > 0 for l in linhas)},
        "perguntas_com_nome": {"cru": sum(l["cru"]["identificadores"]["nome"] > 0 for l in linhas),
                               "enxuta": sum(l["enxuta"]["identificadores"]["nome"] > 0 for l in linhas)},
        "busca_sem_filtro_pac01": {"observations": sem_filtro_n, "tokens": sem_filtro_tok},
        "perguntas": linhas,
    }
    (RESULTS / "resultado.json").write_text(json.dumps(out, ensure_ascii=False, indent=2, default=list) + "\n", encoding="utf-8")
    imprimir(out)


def imprimir(o):
    print(f"Bundle sintético: {o['bundle']}  |  servidor subiu em {o['partida_ms']} ms\n")
    print(f"{'nº':>2}  {'pergunta':<58} {'cru tok':>7} {'enx tok':>7}  certa c/e  CPF c/e")
    for l in o["perguntas"]:
        c, e = l["cru"], l["enxuta"]
        print(f"{l['n']:>2}  {l['pergunta'][:58]:<58} {c['tokens']['o200k_base']:>7} {e['tokens']['o200k_base']:>7}"
              f"  {'sim' if c['certa'] else 'NÃO':>3}/{'sim' if e['certa'] else 'NÃO':<3}  {c['identificadores']['cpf']}/{e['identificadores']['cpf']}")
    t = o["tokens_total"]
    print(f"\ntotal de tokens nas respostas (o200k_base): cru {t['cru']['o200k_base']} · enxuta {t['enxuta']['o200k_base']}"
          f"  (cl100k_base: {t['cru']['cl100k_base']} · {t['enxuta']['cl100k_base']})")
    print(f"respostas certas: cru {o['certas']['cru']}/10 · enxuta {o['certas']['enxuta']}/10")
    print(f"perguntas cuja resposta levou o CPF junto: cru {o['perguntas_com_cpf']['cru']}/10 · enxuta {o['perguntas_com_cpf']['enxuta']}/10")
    print(f"perguntas cuja resposta levou o nome junto: cru {o['perguntas_com_nome']['cru']}/10 · enxuta {o['perguntas_com_nome']['enxuta']}/10")
    print(f"identificadores nas 10 respostas, cru: {o['identificadores_total']['cru']}")
    print(f"identificadores nas 10 respostas, enxuta: {o['identificadores_total']['enxuta']}")
    tl = o["tools_list_tokens"]
    print(f"definições das 3 tools (o200k_base): cruas {tl['cruas']['o200k_base']} · enxutas {tl['enxutas']['o200k_base']}")
    b = o["busca_sem_filtro_pac01"]
    print(f"busca crua sem filtro de código (pac-01): {b['observations']} Observation, {b['tokens']['o200k_base']} tokens")


if __name__ == "__main__":
    main()
