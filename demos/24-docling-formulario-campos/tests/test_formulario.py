import json
import subprocess
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(AQUI))


def test_gabarito_e_pdf(tmp_path):
    subprocess.run([sys.executable, str(AQUI / "gera_formulario.py"), str(tmp_path)], check=True)
    gab = json.loads((tmp_path / "gabarito.json").read_text(encoding="utf-8"))
    assert len(gab) == 28
    assert (tmp_path / "ficha_admissao_sintetica.pdf").stat().st_size < 50_000


def test_normalizacao():
    import demo
    assert demo.norm("Leito:") == "leito"
    assert demo.norm("Convênio ......") != "convênio"          # pontilhado conta como erro
    assert demo.sem_pontilhado("Convênio ......") == "convênio"


def test_resultado_gravado():
    r = json.loads((AQUI / "results" / "resultado.json").read_text(encoding="utf-8"))
    assert r["versoes"]["docling"] == "2.157.0"
    assert r["modos"]["classifier"]["certos"] > r["modos"]["geometric"]["certos"]
