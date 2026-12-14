import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import demo  # noqa: E402
import gera_recursos  # noqa: E402


def test_dado_sintetico_tem_200_r4_validos():
    recursos = gera_recursos.gerar()
    assert len(recursos) == 200
    ok, falha, _ = demo.validar(recursos, demo.modelo_r4b)
    assert sum(ok.values()) == 200 and not falha


def test_numeros_do_artigo():
    res = demo.rodar()
    print(f"\nR5 padrão recusou {res['r5_recusados']} de 200; convertidos aceitos {res['convertidos_aceitos_r5']}; "
          f"Encounter com 'finished' aceito em R5: {res['encounter_status_fora_do_r5_aceitos']} de 20")
    assert res["r5_recusados"] == 97
    assert res["tipos_r5_0"] == ["Encounter", "MedicationRequest"]
    assert res["convertidos_aceitos_r5"] == 200
    assert res["encounter_status_fora_do_r5_aceitos"] == 8
    assert res["encounter_status_inventado_aceito"] is True
    assert res["encounter_status_fora_do_r5_depois_do_mapa"] == 0


def test_results_bate_com_a_execucao():
    gravado = json.loads((Path(__file__).resolve().parents[1] / "results" / "resultado.json").read_text())
    atual = demo.rodar()
    gravado.pop("versoes"); atual.pop("versoes")
    assert gravado == atual
