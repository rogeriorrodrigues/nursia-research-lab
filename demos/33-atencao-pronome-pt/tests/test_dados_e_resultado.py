import json
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(AQUI))

import gera_dados  # noqa: E402


def test_conjuntos_balanceados():
    a, b = gera_dados.conjunto_a(), gera_dados.conjunto_b()
    assert len(a) == 20 and len(b) == 40
    assert sum(f["certo"] == 1 for f in a) == 10
    assert sum(f["certo"] == 1 for f in b) == 20


def test_genero_decide_no_conjunto_a():
    for f in gera_dados.conjunto_a():
        alvo = f["n1"] if f["certo"] == 1 else f["n2"]
        artigo = f["texto"].lower().split(alvo)[0].split()[-1]
        assert (artigo == "o") == (f["pronome"] == "ele"), f


def test_pares_gemeos_trocam_o_referente():
    b = gera_dados.conjunto_b()
    for x, y in zip(b[0::2], b[1::2]):
        assert x["par"] == y["par"] and x["certo"] != y["certo"]
        ini = x["texto"].split(" porque ")[0]
        assert y["texto"].startswith(ini)


def test_span_acha_o_pronome_depois_do_porque():
    from demo import span_palavra
    t = "A enfermeira chamou ela porque ela estava com pressa."
    ini, fim = span_palavra(t, "ela", depois=t.index("porque"))
    assert t[ini:fim] == "ela" and ini > t.index("porque")


def test_resultado_gravado_bate_com_a_saida():
    r = json.load(open(AQUI / "results" / "resultado.json", encoding="utf-8"))
    saida = (AQUI / "results" / "saida.txt").read_text(encoding="utf-8")
    for m in r["encoders"]:
        assert f"acertou {m['sentido']['acerto_teste_20']}/20 nos pares 10-19" in saida
        assert m["sentido"]["acerto_teste_20"] <= 20
    assert r["gpt2"]["tired_vs_dirty_maior_diferenca_no_it"] == 0.0
