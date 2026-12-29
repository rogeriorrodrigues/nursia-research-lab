"""Gera as frases sintéticas da demo 33. Nenhum dado de paciente real.

Conjunto A (gênero): os dois substantivos têm gêneros diferentes, e o pronome
(ele/ela) só concorda com um. A resposta certa sai da gramática.

Conjunto B (sentido): 20 pares gêmeos. Os dois substantivos têm o mesmo gênero
e as duas frases do par só diferem no fim; essa troca muda a quem o pronome se
refere. Quem resolve tem que usar o sentido, não o gênero nem a posição.
"""
import json
from pathlib import Path

# (masculino, feminino) com artigo
PAPEIS = [("o enfermeiro", "a paciente"), ("o médico", "a técnica"),
          ("o paciente", "a enfermeira"), ("o técnico", "a médica"),
          ("o cuidador", "a idosa")]
VERBOS = ["avaliou", "chamou", "procurou", "esperou"]  # 5 papéis x 4 verbos = 20
MOTIVO = "estava com pressa"  # serve pros dois, então só o gênero decide


def conjunto_a():
    frases = []
    i = 0
    for p, (m, f) in enumerate(PAPEIS):
        for v, verbo in enumerate(VERBOS):
            masc_primeiro = (p + v) % 2 == 0
            primeiro, segundo = (m, f) if masc_primeiro else (f, m)
            ref_primeiro = (v // 2) == 0  # metade aponta pro 1º, metade pro 2º
            alvo = primeiro if ref_primeiro else segundo
            pron = "ele" if alvo.startswith("o ") else "ela"
            texto = f"{primeiro[0].upper()}{primeiro[1:]} {verbo} {segundo} porque {pron} {MOTIVO}."
            frases.append({"id": f"A{i:02d}", "texto": texto, "pronome": pron,
                           "n1": primeiro.split()[1], "n2": segundo.split()[1],
                           "certo": 1 if ref_primeiro else 2})
            i += 1
    return frases


# (início comum, pronome, n1, n2, [(fim, referente 1 ou 2), (fim, referente 1 ou 2)])
GEMEOS = [
    ("A enfermeira medicou a paciente porque", "ela", "enfermeira", "paciente",
     [("sentia dor.", 2), ("estava de plantão.", 1)]),
    ("O técnico acalmou o paciente porque", "ele", "técnico", "paciente",
     [("estava ansioso.", 2), ("tinha experiência.", 1)]),
    ("A médica examinou a idosa porque", "ela", "médica", "idosa",
     [("caiu no banheiro.", 2), ("era a plantonista.", 1)]),
    ("O enfermeiro chamou o médico porque", "ele", "enfermeiro", "médico",
     [("precisava de uma prescrição.", 1), ("era o responsável pelo leito.", 2)]),
    ("A cuidadora levou a paciente ao banho porque", "ela", "cuidadora", "paciente",
     [("não conseguia andar sozinha.", 2), ("começava o turno às sete.", 1)]),
    ("O residente consultou o preceptor porque", "ele", "residente", "preceptor",
     [("tinha dúvida na dose.", 1), ("conhecia o protocolo.", 2)]),
    ("A farmacêutica ligou para a enfermeira porque", "ela", "farmacêutica", "enfermeira",
     [("encontrou um erro na prescrição.", 1), ("ia administrar o remédio.", 2)]),
    ("O paciente agradeceu ao enfermeiro porque", "ele", "paciente", "enfermeiro",
     [("se sentiu bem cuidado.", 1), ("foi atencioso.", 2)]),
    ("A mãe acordou a enfermeira porque", "ela", "mãe", "enfermeira",
     [("ouviu o bebê tossir.", 1), ("era a responsável pela noite.", 2)]),
    ("O fisioterapeuta ajudou o paciente porque", "ele", "fisioterapeuta", "paciente",
     [("não conseguia levantar.", 2), ("estava livre naquela hora.", 1)]),
    ("A enfermeira repreendeu a estagiária porque", "ela", "enfermeira", "estagiária",
     [("esqueceu de lavar as mãos.", 2), ("era a supervisora do setor.", 1)]),
    ("O médico tranquilizou o pai porque", "ele", "médico", "pai",
     [("estava assustado.", 2), ("já tinha visto o exame.", 1)]),
    ("A técnica avisou a médica porque", "ela", "técnica", "médica",
     [("viu a pressão cair.", 1), ("precisava decidir a conduta.", 2)]),
    ("O enfermeiro virou o paciente porque", "ele", "enfermeiro", "paciente",
     [("estava acamado havia dias.", 2), ("seguia a escala de mudança de decúbito.", 1)]),
    ("A paciente procurou a enfermeira porque", "ela", "paciente", "enfermeira",
     [("sentia tontura.", 1), ("estava no posto.", 2)]),
    ("O motorista levou o paciente ao hospital porque", "ele", "motorista", "paciente",
     [("estava passando mal.", 2), ("conhecia o caminho.", 1)]),
    ("A filha chamou a enfermeira porque", "ela", "filha", "enfermeira",
     [("viu o soro acabar.", 1), ("sabia trocar o soro.", 2)]),
    ("O cirurgião operou o paciente porque", "ele", "cirurgião", "paciente",
     [("tinha apendicite.", 2), ("estava de plantão.", 1)]),
    ("A recepcionista atendeu a paciente porque", "ela", "recepcionista", "paciente",
     [("precisava marcar uma consulta.", 2), ("cuidava do agendamento.", 1)]),
    ("O enfermeiro vacinou o bebê porque", "ele", "enfermeiro", "bebê",
     [("estava com a vacina atrasada.", 2), ("trabalhava na sala de vacina.", 1)]),
]


def conjunto_b():
    frases = []
    for par, (ini, pron, n1, n2, fins) in enumerate(GEMEOS):
        for k, (fim, ref) in enumerate(fins):
            frases.append({"id": f"B{par:02d}{'ab'[k]}", "par": par, "texto": f"{ini} {pron} {fim}",
                           "pronome": pron, "n1": n1, "n2": n2, "certo": ref})
    return frases


if __name__ == "__main__":
    out = Path(__file__).parent / "dados"
    out.mkdir(exist_ok=True)
    for nome, fr in (("genero.jsonl", conjunto_a()), ("sentido.jsonl", conjunto_b())):
        with open(out / nome, "w", encoding="utf-8") as fh:
            for f in fr:
                fh.write(json.dumps(f, ensure_ascii=False) + "\n")
        print(nome, len(fr), "frases; referente no 1º:", sum(f["certo"] == 1 for f in fr))
