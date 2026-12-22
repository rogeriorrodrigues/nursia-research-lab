"""Gera os pares de frases sintéticas da demo 30.

Tudo escrito à mão, sem paciente real. Dois conjuntos:

ACHADOS (30): para cada achado de enfermagem, três frases
  - afirmacao: o achado está presente;
  - parafrase: o mesmo achado, com outras palavras (mesmo sentido);
  - negacao:   o achado está AUSENTE (sentido oposto, quase as mesmas palavras).

INVERSOES (15): pares com as mesmas palavras em outra ordem, que trocam quem tem o quê
  (ex.: "hipertensão presente, diabetes ausente" x "diabetes presente, hipertensão ausente").

Grava dados/achados.jsonl e dados/inversoes.jsonl.
"""
import json
from pathlib import Path

AQUI = Path(__file__).parent

# (id, afirmacao, parafrase, negacao)
ACHADOS = [
    ("a01", "Paciente refere dor torácica.", "Queixa de dor no peito.", "Paciente nega dor torácica."),
    ("a02", "Apresenta febre de 38,5 °C.", "Temperatura axilar de 38,5 °C, febril.", "Não apresenta febre, afebril."),
    ("a03", "Edema em membros inferiores.", "Pernas inchadas, com cacifo.", "Sem edema em membros inferiores."),
    ("a04", "Dispneia aos esforços.", "Falta de ar ao caminhar.", "Nega dispneia aos esforços."),
    ("a05", "Presença de sangramento na ferida operatória.", "Ferida operatória sangrando.", "Ausência de sangramento na ferida operatória."),
    ("a06", "Paciente com náuseas após o almoço.", "Enjoo depois da refeição do meio-dia.", "Paciente sem náuseas após o almoço."),
    ("a07", "Refere alergia a dipirona.", "Alérgico a dipirona, conforme relato.", "Nega alergia a dipirona."),
    ("a08", "Apresenta tosse produtiva.", "Tosse com secreção.", "Não apresenta tosse produtiva."),
    ("a09", "Hiperemia no local do acesso venoso.", "Vermelhidão onde está a punção venosa.", "Sem hiperemia no local do acesso venoso."),
    ("a10", "Paciente confuso e desorientado.", "Desorientado no tempo e no espaço.", "Paciente não está confuso nem desorientado."),
    ("a11", "Diurese presente em fralda.", "Urinou na fralda.", "Diurese ausente em fralda."),
    ("a12", "Refere tontura ao levantar.", "Fica tonto quando se levanta.", "Nega tontura ao levantar."),
    ("a13", "Lesão por pressão em região sacral.", "Úlcera de pressão no sacro.", "Sem lesão por pressão em região sacral."),
    ("a14", "Apresentou vômito após a medicação.", "Vomitou depois de tomar o remédio.", "Não apresentou vômito após a medicação."),
    ("a15", "Dor abdominal intensa.", "Muita dor na barriga.", "Sem dor abdominal."),
    ("a16", "Saturação abaixo de 90% em ar ambiente.", "SpO2 de 88% sem oxigênio.", "Saturação acima de 90% em ar ambiente."),
    ("a17", "Paciente apresentou queda do leito.", "Caiu da cama durante a noite.", "Paciente não apresentou queda do leito."),
    ("a18", "Evacuação presente, fezes líquidas.", "Diarreia, evacuou líquido.", "Evacuação ausente há três dias."),
    ("a19", "Refere prurido no corpo.", "Coceira pelo corpo.", "Nega prurido no corpo."),
    ("a20", "Cianose de extremidades.", "Pontas dos dedos arroxeadas.", "Sem cianose de extremidades."),
    ("a21", "Aceitou bem a dieta oferecida.", "Comeu toda a refeição.", "Não aceitou a dieta oferecida."),
    ("a22", "Paciente agitado, tentou retirar a sonda.", "Inquieto, puxou a sonda.", "Paciente calmo, não tentou retirar a sonda."),
    ("a23", "Presença de secreção purulenta no dreno.", "Dreno com pus.", "Ausência de secreção purulenta no dreno."),
    ("a24", "Refere cefaleia frontal.", "Dor de cabeça na testa.", "Nega cefaleia frontal."),
    ("a25", "Pressão arterial elevada, 170 por 100.", "Hipertenso na aferição, 170/100 mmHg.", "Pressão arterial não está elevada."),
    ("a26", "Glicemia capilar baixa, 52 mg/dL.", "Hipoglicemia na glicemia capilar.", "Glicemia capilar sem hipoglicemia."),
    ("a27", "Paciente com sonolência excessiva.", "Muito sonolento, difícil de acordar.", "Paciente sem sonolência excessiva."),
    ("a28", "Apresenta crepitações em base pulmonar.", "Estertores na base do pulmão.", "Não apresenta crepitações em base pulmonar."),
    ("a29", "Infiltração no acesso periférico.", "Soro vazou para fora da veia.", "Sem infiltração no acesso periférico."),
    ("a30", "Refere dor ao urinar.", "Ardência quando urina.", "Nega dor ao urinar."),
]

# (id, frase_x, frase_y): mesmas palavras, papéis trocados, sentido diferente
INVERSOES = [
    ("i01", "Hipertensão presente, diabetes ausente.", "Diabetes presente, hipertensão ausente."),
    ("i02", "Dipirona suspensa, paracetamol mantido.", "Paracetamol suspenso, dipirona mantida."),
    ("i03", "Dor no braço direito, sem dor no esquerdo.", "Dor no braço esquerdo, sem dor no direito."),
    ("i04", "Mãe com câncer de mama, pai sem câncer.", "Pai com câncer de mama, mãe sem câncer."),
    ("i05", "Insulina antes do jantar, não antes do almoço.", "Insulina antes do almoço, não antes do jantar."),
    ("i06", "Edema na perna esquerda, perna direita normal.", "Edema na perna direita, perna esquerda normal."),
    ("i07", "Alergia a penicilina, tolera cefalexina.", "Alergia a cefalexina, tolera penicilina."),
    ("i08", "Febre pela manhã, afebril à noite.", "Febre à noite, afebril pela manhã."),
    ("i09", "Acesso no braço direito, curativo no esquerdo.", "Acesso no braço esquerdo, curativo no direito."),
    ("i10", "Tosse melhorou, dispneia piorou.", "Dispneia melhorou, tosse piorou."),
    ("i11", "Omeprazol em jejum, losartana após o café.", "Losartana em jejum, omeprazol após o café."),
    ("i12", "Dreno 1 com secreção, dreno 2 seco.", "Dreno 2 com secreção, dreno 1 seco."),
    ("i13", "Pupila direita maior que a esquerda.", "Pupila esquerda maior que a direita."),
    ("i14", "Glicemia alta antes, normal depois da insulina.", "Glicemia normal antes, alta depois da insulina."),
    ("i15", "Enfermeira avaliou o técnico.", "Técnico avaliou a enfermeira."),
]


def main():
    d = AQUI / "dados"
    d.mkdir(exist_ok=True)
    with open(d / "achados.jsonl", "w", encoding="utf-8") as f:
        for i, a, p, n in ACHADOS:
            f.write(json.dumps({"id": i, "afirmacao": a, "parafrase": p, "negacao": n}, ensure_ascii=False) + "\n")
    with open(d / "inversoes.jsonl", "w", encoding="utf-8") as f:
        for i, x, y in INVERSOES:
            f.write(json.dumps({"id": i, "x": x, "y": y}, ensure_ascii=False) + "\n")
    print(f"{len(ACHADOS)} achados (afirmação, paráfrase, negação) e {len(INVERSOES)} pares invertidos em dados/")


if __name__ == "__main__":
    main()
