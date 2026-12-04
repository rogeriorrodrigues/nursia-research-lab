"""Confere a afirmação central a partir de results/resultado.json (rode demo.py antes)."""
import json
from pathlib import Path

R = json.loads((Path(__file__).parent.parent / "results" / "resultado.json").read_text(encoding="utf-8"))


def test_as_duas_formas_acertam_as_10():
    print(f"\ncertas: {R['certas']}")
    assert R["certas"] == {"cru": 10, "enxuta": 10}


def test_enxuta_custa_menos_tokens():
    t = R["tokens_total"]
    print(f"tokens o200k_base: cru {t['cru']['o200k_base']} · enxuta {t['enxuta']['o200k_base']}")
    assert t["enxuta"]["o200k_base"] * 10 < t["cru"]["o200k_base"]


def test_enxuta_nao_leva_identificador():
    print(f"identificadores cru: {R['identificadores_total']['cru']}")
    assert all(v == 0 for v in R["identificadores_total"]["enxuta"].values())
    assert R["identificadores_total"]["cru"]["cpf"] > 0
