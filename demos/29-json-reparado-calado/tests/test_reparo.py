"""Teste mínimo: confere os dados sintéticos e a afirmação central da demo."""
import json
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(AQUI))

import demo  # noqa: E402
import gera_saidas  # noqa: E402


def _linhas():
    gera_saidas.main()
    return [json.loads(l) for l in (AQUI / "dados" / "saidas.jsonl").read_text(encoding="utf-8").splitlines()]


def test_dados_sinteticos():
    linhas = _linhas()
    assert len(linhas) == 200
    assert all(l["gabarito"]["paciente_id"].startswith("SINT-") for l in linhas)
    for l in linhas:
        if l["defeito"] == "controle":
            assert json.loads(l["texto"]) == l["gabarito"]


def test_reparo_conserta_formato_mas_aceita_corte_calado():
    texto = '{"paciente_id": "SINT-0001", "pa_sistolica": 120, "pa_diastolica": 80, "fc": 80, "fr": 16, ' \
            '"spo2": 97, "temperatura": 36.5, "dor": 2, "jejum": false, "alergias": [], ' \
            '"observacao": "Refere tontura ao levantar, orientado a cha'
    ficha = demo.Ficha.model_validate(demo.reparo(texto))
    assert ficha.observacao == "Refere tontura ao levantar, orientado a cha"
    try:
        demo.freio(texto)
        assert False, "freio deveria recusar resposta sem chave de fechamento"
    except ValueError:
        pass


def test_numeros_da_demo():
    linhas = _linhas()
    totais = {}
    for nome, fn in demo.CAMINHOS.items():
        c = {"certo": 0, "recusado": 0, "errado_calado": 0}
        for l in linhas:
            c[demo.avalia(fn, l["texto"], l["gabarito"])[0]] += 1
        totais[nome] = c
    print(totais)
    assert totais["estrito"]["certo"] == 20
    assert totais["reparo"]["certo"] == 160 and totais["reparo"]["errado_calado"] == 9
    assert totais["strict"]["errado_calado"] == 9
    assert totais["freio"]["certo"] == 160 and totais["freio"]["errado_calado"] == 0
