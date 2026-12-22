"""Teste mínimo, sem rede e sem modelo: confere os dados e a conta do cosseno."""
import json
import sys
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(AQUI))

from demo import cos_pares, normaliza  # noqa: E402
from gera_dados import ACHADOS, INVERSOES  # noqa: E402


def test_30_achados_e_15_invertidos_sem_repetir():
    assert len(ACHADOS) == 30 and len({a[0] for a in ACHADOS}) == 30
    assert len(INVERSOES) == 15 and len({i[0] for i in INVERSOES}) == 15


def test_negacao_e_diferente_da_afirmacao():
    for _, a, p, n in ACHADOS:
        assert a != n and a != p


def test_cosseno_de_vetor_com_ele_mesmo_e_1_e_ortogonal_e_0():
    a = normaliza([[1.0, 2.0, 3.0], [1.0, 0.0, 0.0]])
    b = normaliza([[2.0, 4.0, 6.0], [0.0, 5.0, 0.0]])
    assert np.allclose(cos_pares(a, b), [1.0, 0.0])


def test_resultado_gravado_mostra_o_problema():
    r = json.loads((AQUI / "results" / "resultado.json").read_text(encoding="utf-8"))["modelos"]
    for nome, m in r.items():
        # em todos os modelos, a negação fica mais perto que a paráfrase na maioria dos achados
        assert m["negacao_mais_perto_que_parafrase"] >= 15, nome
        # e a frase com a ordem invertida passa do corte em todos os pares
        assert m["invertida_acima_do_corte"] == 15, nome
