"""
Os mesmos 200 recursos FHIR R4 válidos, lidos de três jeitos com fhir.resources 8.4.0:
  1. pelo subpacote R4B (fhir.resources.R4B), o mais perto de R4 que a biblioteca tem;
  2. pelo import padrão (fhir.resources.<tipo>), que desde a 7.0.0 é FHIR R5;
  3. pelo R5 de novo, depois de um conversor mínimo de R4 pra R5 (r4_para_r5).
Depois confere o que o modelo R5 aceita sem reclamar: o status do Encounter.
Grava results/saida.txt e results/resultado.json.
"""

import copy
import json
import platform
from collections import Counter, defaultdict
from importlib.metadata import version
from pathlib import Path

from fhir.resources import get_fhir_model_class as modelo_r5
from fhir.resources.R4B import get_fhir_model_class as modelo_r4b
from pydantic import ValidationError

AQUI = Path(__file__).parent
DADOS = AQUI / "dados" / "recursos_r4.jsonl"
RES = AQUI / "results"

# Value set encounter-status, conferido em hl7.org/fhir/R4 e hl7.org/fhir/R5 em 13/12/2026.
STATUS_ENCOUNTER_R5 = {"planned", "in-progress", "on-hold", "discharged", "completed",
                       "cancelled", "discontinued", "entered-in-error", "unknown"}
# Mapa da página de diferenças R4 -> R5 do Encounter ("finished" virou "completed").
STATUS_R4_PARA_R5 = {"finished": "completed", "arrived": "in-progress", "triaged": "in-progress",
                     "onleave": "on-hold"}


def para_reason(lista_cc):
    """R4 reasonCode (CodeableConcept[]) -> R5 CodeableReference[]."""
    return [{"concept": c} for c in lista_cc]


def r4_para_r5(r4: dict, mapear_status: bool = False) -> dict:
    """Conversor mínimo: só os campos que os 200 recursos usam. Não é um conversor geral."""
    r = copy.deepcopy(r4)
    t = r["resourceType"]
    if "reasonCode" in r:
        if t == "Encounter":  # no Encounter R5, reason é um elemento com value: CodeableReference[]
            r["reason"] = [{"value": para_reason(r.pop("reasonCode"))}]
        else:
            r["reason"] = para_reason(r.pop("reasonCode"))
    if t == "Encounter":
        r["class"] = [{"coding": [r["class"]]}]
        r["actualPeriod"] = r.pop("period")
        if "hospitalization" in r:
            r["admission"] = r.pop("hospitalization")
        if mapear_status:
            r["status"] = STATUS_R4_PARA_R5.get(r["status"], r["status"])
    elif t == "MedicationRequest":
        r["medication"] = {"concept": r.pop("medicationCodeableConcept")}
    elif t == "Procedure" and "performedDateTime" in r:
        r["occurrenceDateTime"] = r.pop("performedDateTime")
    elif t in ("Condition", "AllergyIntolerance"):
        participantes = []
        if "recorder" in r and t == "AllergyIntolerance":
            participantes.append({"function": {"text": "recorder"}, "actor": r.pop("recorder")})
        if t == "Condition":
            for campo in ("recorder", "asserter"):
                if campo in r:
                    participantes.append({"function": {"text": campo}, "actor": r.pop(campo)})
        if participantes:
            r["participant"] = participantes
        if t == "AllergyIntolerance" and "type" in r:
            r["type"] = {"coding": [{"system": "http://hl7.org/fhir/allergy-intolerance-type",
                                      "code": r["type"]}]}
    elif t == "Immunization":
        r.pop("education", None)  # R5 não tem; a informação se perde
    return r


def ler(caminho=DADOS):
    return [json.loads(l) for l in caminho.read_text(encoding="utf-8").splitlines() if l.strip()]


def validar(recursos, fabrica):
    """Devolve (aceitos por tipo, recusados por tipo, campos que derrubaram)."""
    ok, falha, campos = Counter(), Counter(), Counter()
    for r in recursos:
        t = r["resourceType"]
        try:
            fabrica(t).model_validate(r)
            ok[t] += 1
        except ValidationError as e:
            falha[t] += 1
            for campo in sorted({f"{t}.{er['loc'][0]}" for er in e.errors() if er["loc"]}):
                campos[campo] += 1
    return ok, falha, campos


def rodar():
    recursos = ler()
    tipos = list(dict.fromkeys(r["resourceType"] for r in recursos))
    ok4, f4, _ = validar(recursos, modelo_r4b)
    ok5, f5, campos5 = validar(recursos, modelo_r5)
    convertidos = [r4_para_r5(r) for r in recursos]
    okc, fc, camposc = validar(convertidos, modelo_r5)

    # O que passa calado: status de Encounter que não existe no R5, aceito pelo modelo R5.
    enc = [r for r in convertidos if r["resourceType"] == "Encounter"]
    aceitos_fora = [r["status"] for r in enc if r["status"] not in STATUS_ENCOUNTER_R5
                    and _aceita(r)]
    inventado = dict(next(r for r in enc if _aceita(r)), status="status-que-nao-existe")
    enc_mapeados = [r4_para_r5(r, mapear_status=True) for r in recursos if r["resourceType"] == "Encounter"]
    fora_depois = sum(r["status"] not in STATUS_ENCOUNTER_R5 for r in enc_mapeados)

    linhas_conversor = _linhas_de(r4_para_r5)
    return {
        "versoes": {"python": platform.python_version(), "fhir.resources": version("fhir.resources"),
                    "fhir-core": version("fhir-core"), "pydantic": version("pydantic")},
        "total": len(recursos),
        "por_tipo": {t: {"r4b_ok": ok4[t], "r5_ok": ok5[t], "r5_convertido_ok": okc[t]} for t in tipos},
        "r4b_aceitos": sum(ok4.values()),
        "r5_aceitos": sum(ok5.values()),
        "r5_recusados": sum(f5.values()),
        "tipos_r5_100": [t for t in tipos if ok5[t] == 20],
        "tipos_r5_0": [t for t in tipos if ok5[t] == 0],
        "campos_que_derrubaram_r5": dict(campos5.most_common()),
        "convertidos_aceitos_r5": sum(okc.values()),
        "campos_que_derrubaram_convertidos": dict(camposc.most_common()),
        "linhas_do_conversor": linhas_conversor,
        "encounter_status_r4": dict(Counter(r["status"] for r in enc)),
        "encounter_status_fora_do_r5_aceitos": len(aceitos_fora),
        "encounter_status_inventado_aceito": _aceita(inventado),
        "encounter_status_fora_do_r5_depois_do_mapa": fora_depois,
        "encounter_status_enum_no_modelo": _enum_status(),
        "immunization_education_descartados": sum(1 for r in recursos if r["resourceType"] == "Immunization" and "education" in r),
    }


def _enum_status():
    """A lista de códigos do R5 está nos metadados do campo, mas a validação não usa."""
    from fhir.resources.encounter import Encounter
    return Encounter.model_fields["status"].json_schema_extra.get("enum_values")


def _aceita(r):
    try:
        modelo_r5(r["resourceType"]).model_validate(r)
        return True
    except ValidationError:
        return False


def _linhas_de(func):
    import inspect
    src = inspect.getsource(func).splitlines()
    return sum(1 for l in src[1:] if l.strip() and not l.strip().startswith(('"""', "#")))


def relatorio(res):
    v = res["versoes"]
    out = [f"fhir.resources {v['fhir.resources']} (fhir-core {v['fhir-core']}, pydantic {v['pydantic']}), Python {v['python']}",
           f"{res['total']} recursos FHIR R4 sintéticos e válidos, 10 tipos x 20", "",
           f"{'tipo':<20}{'R4B':>6}{'R5 padrão':>11}{'R5 convertido':>15}"]
    for t, c in res["por_tipo"].items():
        out.append(f"{t:<20}{c['r4b_ok']:>6}{c['r5_ok']:>11}{c['r5_convertido_ok']:>15}")
    out.append(f"{'total':<20}{res['r4b_aceitos']:>6}{res['r5_aceitos']:>11}{res['convertidos_aceitos_r5']:>15}")
    out += ["", f"Recusados pelo import padrão (R5): {res['r5_recusados']} de {res['total']}",
            "Campos que derrubaram (recursos por campo):"]
    out += [f"  {k}: {n}" for k, n in res["campos_que_derrubaram_r5"].items()]
    out += ["", f"Conversor r4_para_r5: {res['linhas_do_conversor']} linhas de código; aceitos depois: {res['convertidos_aceitos_r5']} de {res['total']}",
            f"Immunization.education descartado na conversão (R5 não tem o campo): {res['immunization_education_descartados']} recursos",
            "", f"Status dos 20 Encounter (R4): {res['encounter_status_r4']}",
            f"Encounter convertido com status que não existe no R5 e mesmo assim aceito: {res['encounter_status_fora_do_r5_aceitos']} de 20",
            f"Encounter com status 'status-que-nao-existe' aceito pelo modelo R5: {res['encounter_status_inventado_aceito']}",
            f"Lista de status no metadado do campo Encounter.status (R5): {res['encounter_status_enum_no_modelo']}",
            f"Com o mapa de status (finished -> completed): fora do R5 {res['encounter_status_fora_do_r5_depois_do_mapa']} de 20"]
    return "\n".join(out)


if __name__ == "__main__":
    res = rodar()
    RES.mkdir(exist_ok=True)
    (RES / "resultado.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    txt = relatorio(res)
    (RES / "saida.txt").write_text(txt + "\n", encoding="utf-8")
    print(txt)
