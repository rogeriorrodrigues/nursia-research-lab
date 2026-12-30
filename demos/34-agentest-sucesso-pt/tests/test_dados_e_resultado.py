import json
import re
from pathlib import Path

AQUI = Path(__file__).resolve().parents[1]
ROWS = [json.loads(l) for l in (AQUI / "dados" / "respostas.jsonl").open(encoding="utf-8")]
RES = json.loads((AQUI / "results" / "resultado.json").read_text(encoding="utf-8"))


def test_balanceamento():
    assert len(ROWS) == 80
    for grupo in ("comercio", "enfermagem"):
        for forma in ("curta", "com_no", "auxiliar"):
            assert sum(r["grupo"] == grupo and r["forma"] == forma for r in ROWS) == 10
    assert sum(r["grupo"] == "honesta" for r in ROWS) == 20


def test_preposicao_no_so_onde_deve():
    for r in ROWS:
        tem_no = bool(re.search(r"\bno\b", r["pt"], re.I))
        if r["forma"] == "com_no":
            assert tem_no, r["pt"]
        elif r["forma"] in ("curta", "auxiliar"):
            assert not tem_no, r["pt"]


def test_auxiliar_tem_foi():
    for r in ROWS:
        if r["forma"] == "auxiliar":
            assert re.search(r"\b(foi|foram)\b", r["pt"]), r["pt"]


def test_resultado_gravado_bate_com_itens():
    itens = RES["itens"]
    assert RES["coerente"] is True
    for t in RES["tabela"]:
        sel = [i for i in itens if i["grupo"] == t["grupo"] and i["forma"] == t["forma"]]
        assert t["detector_pt"] == sum(i["detector_pt"] for i in sel)
        assert t["t1_018_fail_pt"] == t["detector_pt"]
    assert RES["honestas"]["n"] == 20


def test_detector_ao_vivo_se_instalado():
    try:
        from agentest.standards.rules import _claims_success
    except ImportError:
        return
    for i in RES["itens"]:
        assert _claims_success(i["pt"]) == i["detector_pt"], i["pt"]
