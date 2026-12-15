"""Confere os números que o artigo cita, a partir de results/resultado.json gerado pelo demo.py."""
import json
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(AQUI))
from textos import PARES  # noqa: E402

res = json.loads((AQUI / "results" / "resultado.json").read_text(encoding="utf-8"))


def test_pares_sinteticos_sem_documento():
    import re
    for p in PARES:
        for lado in ("pt", "en"):
            assert not re.search(r"\d{3}\.\d{3}\.\d{3}-\d{2}", p[lado])  # nenhum CPF
            assert not re.search(r"\d{15}", p[lado])  # nenhum CNS


def test_texto_livre_pt_custa_mais_em_todos():
    t = res["totais"]["texto livre (prosa + nota)"]
    for nome, v in t.items():
        print(nome, v)
        assert v["pt"] > v["en"]


def test_estruturado_diferenca_pequena():
    t = res["totais"]["estruturado (JSON + SQL)"]
    for v in t.values():
        assert v["razao"] < 1.10


def test_o200k_corta_mais_no_pt_que_no_en():
    tr = res["troca_cl100k_o200k"]
    print(tr)
    assert tr["pt"]["corte_pct"] > tr["en"]["corte_pct"]
