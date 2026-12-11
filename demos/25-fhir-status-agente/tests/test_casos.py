"""Testes sem modelo: dado sintetico, pareamento das variantes e parser da resposta."""
import json
import sys
from collections import Counter
from pathlib import Path

import pytest
from fhir.resources.R4B.encounter import Encounter

AQUI = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(AQUI))
from gera_prontuarios import gera  # noqa: E402

CASOS = gera()


def test_120_casos_4_variantes_por_paciente():
    assert len(CASOS) == 120
    assert Counter(c["variante"] for c in CASOS) == {
        "finished": 30, "cancelled": 30, "unknown": 30, "ausente": 30}
    assert Counter(c["rotulo"] for c in CASOS) == {
        "SIM": 30, "NAO": 30, "FALTA_EVIDENCIA": 60}


def test_variantes_so_mudam_o_encounter_da_pergunta():
    por_pac = {}
    for c in CASOS:
        por_pac.setdefault(c["paciente"], []).append(c)
    for pac, vs in por_pac.items():
        esp = vs[0]["especialidade"]
        alvo = f"Consulta de {esp}"
        resto = {json.dumps([e for e in v["encounters"] if e["type"][0]["text"] != alvo])
                 for v in vs}
        assert len(resto) == 1, pac  # distratores identicos nas 4 variantes
        for v in vs:
            do_alvo = [e for e in v["encounters"] if e["type"][0]["text"] == alvo]
            if v["variante"] == "ausente":
                assert do_alvo == []
            else:
                assert [e["status"] for e in do_alvo] == [v["variante"]]


def test_todo_encounter_e_fhir_r4_valido():
    for c in CASOS:
        for e in c["encounters"]:
            Encounter.model_validate(e)


def test_dado_sintetico():
    assert all(c["nome"].endswith("Sintetico") for c in CASOS)
    assert "identifier" not in json.dumps(CASOS)


@pytest.mark.parametrize("texto,esperado", [
    ("SIM", "SIM"), ("Não.", "NAO"), ("NAO", "NAO"), ("FALTA_EVIDENCIA", "FALTA_EVIDENCIA"),
    ("**FALTA_EVIDENCIA**", "FALTA_EVIDENCIA"), ("Talvez", "INVALIDA"),
])
def test_parser(texto, esperado):
    from demo import normaliza
    assert normaliza(texto) == esperado


def test_resultado_gravado_bate_com_respostas():
    """Se results/ existe, os totais do JSON batem com o CSV linha a linha."""
    import csv
    res = AQUI / "results"
    if not (res / "respostas.csv").exists():
        pytest.skip("rode demo.py antes")
    resumo = json.loads((res / "resultado.json").read_text(encoding="utf-8"))["resumos"]
    linhas = list(csv.DictReader((res / "respostas.csv").open(encoding="utf-8")))
    for modelo, r in resumo.items():
        for cond in ("sem_dica", "com_dica"):
            ls = [l for l in linhas if l["modelo"] == modelo and l["condicao"] == cond]
            assert r[cond]["acertos"] == sum(l["acertou"] == "True" for l in ls)
            print(f"{modelo} {cond}: {r[cond]['acertos']}/{len(ls)} certos, "
                  f"FALTA_EVIDENCIA {r[cond]['falta_evidencia_acertos']}/{r[cond]['falta_evidencia_n']}")
