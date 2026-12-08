"""Gera notas de evolucao de enfermagem 100% sinteticas, cada uma com 1 CPF.

O CPF e invalido por construcao (o 2o digito verificador e trocado de proposito),
entao nao existe pessoa com esse numero. Nome com sobrenome "Sintetico".
Metade dos CPFs vai formatado (123.456.789-09), metade so com digitos.
"""
import json
import random
from pathlib import Path

SEMENTE = 22
N_NOTAS = 500

NOMES = ["Ana", "Bruno", "Carla", "Diego", "Elisa", "Fabio", "Gisele", "Heitor",
         "Iara", "Joao", "Katia", "Luiz", "Marta", "Nilo", "Olga", "Paulo"]

FRASES = [
    "Paciente consciente, orientado, comunicativo, deambulando com auxilio.",
    "Refere dor leve em regiao lombar, nota 3 na escala numerica.",
    "Sinais vitais: PA 128x82 mmHg, FC 84 bpm, FR 18 irpm, Tax 36,4 C, SpO2 96% em ar ambiente.",
    "Aceitou parcialmente a dieta oferecida no almoco.",
    "Acesso venoso periferico em membro superior esquerdo, sem sinais flogisticos.",
    "Diurese espontanea, presente, de aspecto claro. Evacuacao ausente ha 2 dias.",
    "Realizado curativo em ferida operatoria, sem exsudato, bordas aproximadas.",
    "Orientado quanto ao risco de queda; grades elevadas e campainha ao alcance.",
    "Glicemia capilar de 142 mg/dL antes do jantar, conforme prescricao.",
    "Familiar presente durante a visita, recebeu orientacoes sobre a alta.",
    "Mantem repouso relativo no leito, mudanca de decubito a cada 2 horas.",
    "Sem queixas de nausea ou vomito no periodo.",
    "Administrada medicacao conforme prescricao medica, sem intercorrencias.",
    "Pele integra, hidratada, sem lesoes por pressao visiveis.",
    "Segue em observacao, plano de cuidados mantido.",
]

MODELOS_CPF = [
    "Paciente {nome} Sintetico, CPF {cpf}, internado no leito {leito}.",
    "Identificacao conferida com a pulseira: {nome} Sintetico, CPF {cpf}.",
    "Termo de consentimento assinado por {nome} Sintetico (CPF {cpf}).",
    "Solicitada autorizacao do convenio para {nome} Sintetico, documento {cpf}.",
]


def dv(digitos):
    """Digito verificador do CPF (mod 11)."""
    peso = len(digitos) + 1
    s = sum(int(d) * (peso - i) for i, d in enumerate(digitos))
    r = s % 11
    return "0" if r < 2 else str(11 - r)


def cpf_invalido(rng):
    base = "".join(str(rng.randint(0, 9)) for _ in range(9))
    d1 = dv(base)
    d2_certo = dv(base + d1)
    d2 = str((int(d2_certo) + 1 + rng.randint(0, 8)) % 10)  # nunca o certo
    return base + d1 + d2


def formata(cpf):
    return f"{cpf[:3]}.{cpf[3:6]}.{cpf[6:9]}-{cpf[9:]}"


def gera(n=N_NOTAS, semente=SEMENTE):
    rng = random.Random(semente)
    notas = []
    for i in range(n):
        cpf = cpf_invalido(rng)
        texto_cpf = formata(cpf) if i % 2 == 0 else cpf
        frase_cpf = rng.choice(MODELOS_CPF).format(
            nome=rng.choice(NOMES), cpf=texto_cpf, leito=rng.randint(1, 40))
        corpo = rng.sample(FRASES, rng.randint(6, 12))
        corpo.insert(rng.randint(0, len(corpo)), frase_cpf)
        texto = f"Evolucao de enfermagem, turno {rng.choice(['manha', 'tarde', 'noite'])}.\n" + " ".join(corpo)
        notas.append({"id": f"nota-{i + 1:03d}", "cpf": cpf, "formatado": i % 2 == 0, "texto": texto})
    return notas


if __name__ == "__main__":
    notas = gera()
    destino = Path(__file__).parent / "dados" / "notas.jsonl"
    with destino.open("w", encoding="utf-8") as f:
        for nota in notas:
            f.write(json.dumps(nota, ensure_ascii=False) + "\n")
    tamanhos = [len(n["texto"]) for n in notas]
    print(f"{len(notas)} notas em {destino.name}; de {min(tamanhos)} a {max(tamanhos)} caracteres")
