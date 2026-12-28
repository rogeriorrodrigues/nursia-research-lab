import json
import subprocess
import sys
from pathlib import Path

AQUI = Path(__file__).parent.parent
sys.path.insert(0, str(AQUI))
import demo  # noqa: E402


def setup_module():
    subprocess.run([sys.executable, str(AQUI / "gera_dados.py")], check=True, capture_output=True)


def _carrega():
    ubs = [demo.campos(p) for p in demo.carrega("ubs")]
    hosp = [demo.campos(p) for p in demo.carrega("hospital")]
    verdade = json.loads((AQUI / "dados" / "verdade.json").read_text(encoding="utf-8"))
    return ubs, hosp, verdade


def test_dados_sinteticos():
    ubs, hosp, verdade = _carrega()
    assert len(ubs) == 200 and len(hosp) == 225 and len(verdade) == 135
    assert all(p["cns"] is None or p["cns"].startswith("7") for p in ubs + hosp)


def test_exato_acha_so_os_iguais_e_funde_homonimos():
    ubs, hosp, verdade = _carrega()
    achou, erradas = demo.avalia(demo.casa(ubs, hosp, "exato"), verdade)
    print(f"\nexato: {sum(achou.values())} de 135, {len(erradas)} fusões erradas")
    assert sum(achou.values()) == achou["igual"] == 15
    assert len(erradas) == 10


def test_freio_da_mae_e_cns_derruba_fusao_errada():
    ubs, hosp, verdade = _carrega()
    a, e = demo.avalia(demo.casa(ubs, hosp, "aproximado"), verdade)
    b, f = demo.avalia(demo.casa(ubs, hosp, "cns_mais_regra"), verdade)
    print(f"\naproximado: {sum(a.values())} e {len(e)} fusões · cns_mais_regra: {sum(b.values())} e {len(f)} fusões")
    assert len(f) < len(e)
    assert b["dia_digitado_errado"] < 15


def test_normaliza():
    assert demo.normaliza("Conceição dos Santos") == "conceicao santos"
