"""Gera 200 "respostas de modelo" sintéticas para uma ficha de sinais vitais.

Cada resposta parte de um registro verdadeiro (o gabarito) e recebe um
defeito comum de saída de LLM: cerca de markdown, texto em volta, vírgula
sobrando, aspas simples, comentário, corte por limite de tokens, decimal
com vírgula, literais do Python ou unidade colada no número. 20 respostas
vêm sem defeito, como controle.

Nenhum dado real: paciente_id é SINT-NNNN, valores sorteados com semente fixa.
Grava dados/saidas.jsonl (uma linha por resposta: id, defeito, texto, gabarito).
"""
import json
import random
from pathlib import Path

SEMENTE = 29
POR_DEFEITO = 20

OBS = [
    "Paciente refere dor em região lombar, nega náusea.",
    "Aceitou dieta pastosa, deambula com auxílio.",
    "Curativo em MSE limpo e seco, sem sinais flogísticos.",
    "Refere tontura ao levantar, orientado a chamar a enfermagem.",
    "Diurese presente, aspecto claro, sem queixas urinárias.",
    "Sono interrompido durante a noite, refere ansiedade.",
    "Acesso venoso periférico pérvio, sem flebite.",
    "Tosse produtiva com secreção clara, ausculta com roncos.",
]
ALERGIAS = ["dipirona", "penicilina", "látex", "iodo", "sulfa"]
DEFEITOS = [
    "controle", "cerca_markdown", "texto_em_volta", "virgula_sobrando",
    "aspas_simples", "comentario", "truncado", "decimal_virgula",
    "literais_python", "unidade_no_numero",
]


def registro(rng: random.Random, i: int) -> dict:
    return {
        "paciente_id": f"SINT-{i:04d}",
        "pa_sistolica": rng.randint(95, 175),
        "pa_diastolica": rng.randint(55, 105),
        "fc": rng.randint(52, 128),
        "fr": rng.randint(12, 30),
        "spo2": rng.randint(86, 100),
        "temperatura": round(rng.uniform(35.6, 39.4), 1),
        "dor": rng.randint(0, 10),
        "jejum": rng.random() < 0.3,
        "alergias": rng.sample(ALERGIAS, rng.choice([0, 0, 1, 2])),
        "observacao": rng.choice(OBS),
    }


def com_defeito(rng: random.Random, reg: dict, defeito: str) -> str:
    texto = json.dumps(reg, ensure_ascii=False, indent=2)
    if defeito == "controle":
        return texto
    if defeito == "cerca_markdown":
        return f"```json\n{texto}\n```"
    if defeito == "texto_em_volta":
        return f"Claro! Segue a ficha em JSON:\n{texto}\nSe precisar de mais algum campo, é só pedir."
    if defeito == "virgula_sobrando":
        return texto.replace('\n}', ',\n}')
    if defeito == "aspas_simples":
        return texto.replace('"', "'")
    if defeito == "comentario":
        return texto.replace('"spo2"', '// oximetria em ar ambiente\n  "spo2"')
    if defeito == "truncado":
        corte = int(len(texto) * rng.uniform(0.55, 0.97))
        return texto[:corte]
    if defeito == "decimal_virgula":
        t = f'{reg["temperatura"]:.1f}'
        return texto.replace(f'"temperatura": {t}', f'"temperatura": {t.replace(".", ",")}')
    if defeito == "literais_python":
        return texto.replace("true", "True").replace("false", "False")
    if defeito == "unidade_no_numero":
        return texto.replace(f'"spo2": {reg["spo2"]}', f'"spo2": {reg["spo2"]}%')
    raise ValueError(defeito)


def main() -> None:
    rng = random.Random(SEMENTE)
    linhas = []
    n = 0
    for defeito in DEFEITOS:
        for _ in range(POR_DEFEITO):
            n += 1
            reg = registro(rng, n)
            linhas.append({"id": n, "defeito": defeito, "texto": com_defeito(rng, reg, defeito), "gabarito": reg})
    destino = Path(__file__).parent / "dados" / "saidas.jsonl"
    destino.parent.mkdir(exist_ok=True)
    destino.write_text("".join(json.dumps(l, ensure_ascii=False) + "\n" for l in linhas), encoding="utf-8")
    print(f"{len(linhas)} respostas em {destino.relative_to(Path(__file__).parent)}")


if __name__ == "__main__":
    main()
