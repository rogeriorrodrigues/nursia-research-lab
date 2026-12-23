import json
from pathlib import Path

import demo

AQUI = Path(__file__).resolve().parents[1]


def test_dados_sinteticos():
    linhas = (AQUI / "dados" / "leituras.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(linhas) == 120
    for l in linhas:
        nome = json.loads(l)["leitura"].get("nome_paciente")
        assert nome is None or nome.startswith("Paciente Sintético")


def test_texto_cru_e_estruturado_validado():
    leituras = [json.loads(x) for x in (AQUI / "dados" / "leituras.jsonl").read_text(encoding="utf-8").splitlines()]
    import asyncio
    linhas = asyncio.run(demo.roda([i for i in leituras if i["tipo"] in ("campo_extra", "spo2_zero")]))
    extra_dict = [l for l in linhas if l["tipo"] == "campo_extra" and l["tool"] == "devolve_dict"]
    extra_modelo = [l for l in linhas if l["tipo"] == "campo_extra" and l["tool"] == "devolve_modelo"]
    assert all(l["extra_no_texto"] and not l["extra_no_estruturado"] for l in extra_dict)
    assert not any(l["extra_no_texto"] for l in extra_modelo)
    assert all(l["erro"] for l in linhas if l["tipo"] == "spo2_zero")
    print(f"\ncampo extra no texto: devolve_dict {len(extra_dict)}/10, devolve_modelo 0/10")
