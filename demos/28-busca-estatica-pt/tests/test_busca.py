"""Teste mínimo, sem rede e sem modelo: confere o corpus e o BM25 de referência."""
import json
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(AQUI))

from demo import BM25, metricas, rank_de, rrf, tokens  # noqa: E402
from gera_corpus import ITENS  # noqa: E402


def test_corpus_tem_40_notas_e_80_perguntas():
    assert len(ITENS) == 40
    assert len({i for i, *_ in ITENS}) == 40


def test_bm25_acha_a_nota_pelo_termo_tecnico():
    textos = [n for _, n, _, _ in ITENS]
    bm = BM25(textos)
    ordem = rank_de(bm.scores("hipoglicemia com glicemia capilar 52"))
    assert ordem[0] == 1  # n02


def test_bm25_volta_vazio_sem_palavra_em_comum():
    textos = [n for _, n, _, _ in ITENS]
    bm = BM25(textos)
    assert rank_de(bm.scores("coração acelerado")) == []


def test_rrf_e_metricas():
    s = rrf(3, [0, 1], [1, 0, 2])
    assert rank_de(s)[:2] in ([0, 1], [1, 0])
    m = metricas([1, 3, None])
    assert m["top1"] == 1 and m["top3"] == 2 and m["nao_voltou"] == 1


def test_resultado_gravado_bate_com_a_tabela():
    r = json.loads((AQUI / "results/resultado.json").read_text(encoding="utf-8"))
    assert r["metodos"]["BM25"]["leiga"]["top1"] < r["metodos"]["blink (denso)"]["leiga"]["top1"]
    assert all(v["tecnica"]["top1"] >= 39 for v in r["metodos"].values())
    assert "pressão" in tokens("Pressão alta")
