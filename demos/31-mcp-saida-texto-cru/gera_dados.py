"""Gera leituras sintéticas de sinais vitais, limpas e com defeitos conhecidos.

Nenhum dado real. Os nomes são rótulos óbvios ("Paciente Sintético 01").
Saída: dados/leituras.jsonl (uma leitura por linha, com o tipo de defeito).
"""
import json
import random
from pathlib import Path

random.seed(31)
POR_TIPO = 10


def base(i):
    return {
        "leito": f"L{i:02d}",
        "fc": random.randint(60, 110),
        "spo2": random.randint(92, 99),
        "temp": round(random.uniform(36.0, 37.8), 1),
    }


def defeito(tipo, i):
    r = base(i)
    if tipo == "limpa":
        pass
    elif tipo == "fc_texto":
        r["fc"] = str(r["fc"])
    elif tipo == "fc_decimal_exato":
        r["fc"] = float(r["fc"])
    elif tipo == "fc_decimal_quebrado":
        r["fc"] = r["fc"] + 0.5
    elif tipo == "fc_booleano":
        r["fc"] = True
    elif tipo == "fc_com_unidade":
        r["fc"] = f"{r['fc']} bpm"
    elif tipo == "temp_virgula":
        r["temp"] = str(r["temp"]).replace(".", ",")
    elif tipo == "temp_fahrenheit":
        r["temp"] = round(r["temp"] * 9 / 5 + 32, 1)
    elif tipo == "spo2_zero":
        r["spo2"] = 0
    elif tipo == "spo2_nulo":
        r["spo2"] = None
    elif tipo == "spo2_ausente":
        del r["spo2"]
    elif tipo == "campo_extra":
        r["nome_paciente"] = f"Paciente Sintético {i:02d}"
        r["obs_livre"] = "familiar relata queda em casa ontem"
    return r


TIPOS = [
    "limpa", "fc_texto", "fc_decimal_exato", "campo_extra",
    "fc_decimal_quebrado", "fc_booleano", "fc_com_unidade", "temp_virgula",
    "temp_fahrenheit", "spo2_zero", "spo2_nulo", "spo2_ausente",
]

if __name__ == "__main__":
    out = Path(__file__).parent / "dados" / "leituras.jsonl"
    out.parent.mkdir(exist_ok=True)
    n = 0
    with out.open("w", encoding="utf-8") as f:
        for tipo in TIPOS:
            for k in range(POR_TIPO):
                n += 1
                f.write(json.dumps({"tipo": tipo, "leitura": defeito(tipo, n)}, ensure_ascii=False) + "\n")
    print(f"{n} leituras em {out}")
