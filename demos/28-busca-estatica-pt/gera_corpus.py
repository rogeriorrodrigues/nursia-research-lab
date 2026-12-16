"""Gera o corpus sintético da demo 28: 40 evoluções de enfermagem curtas e 80 perguntas.

Cada evolução descreve um achado com o termo técnico (dispneia, hipoglicemia, flebite...).
Cada evolução tem duas perguntas que só ela responde:
  - "tecnica": usa o termo técnico que está na nota (como um profissional buscaria);
  - "leiga":   diz a mesma coisa com palavras do dia a dia, sem repetir o termo técnico
               (como um aluno, um paciente ou um familiar buscaria).

Tudo é escrito à mão, sem dado real. Nomes de paciente não aparecem: a busca é por achado.
Os sinais vitais variam pra que as notas não sejam idênticas fora do achado.
"""
import json
from pathlib import Path

# (id, evolução, pergunta técnica, pergunta leiga)
ITENS = [
    ("n01", "Paciente refere dispneia aos médios esforços, SpO2 91% em ar ambiente. Instalado cateter nasal a 2 L/min.",
     "dispneia aos esforços com saturação baixa", "falta de ar quando anda um pouco"),
    ("n02", "Episódio de hipoglicemia às 6h, glicemia capilar 52 mg/dL, sudorese e tremor. Administrada glicose 50% conforme protocolo.",
     "hipoglicemia com glicemia capilar 52", "açúcar no sangue muito baixo de madrugada, suando e tremendo"),
    ("n03", "Hipertensão arterial no plantão, PA 182x104 mmHg, cefaleia occipital. Comunicado médico plantonista.",
     "hipertensão arterial com cefaleia occipital", "pressão alta com dor na nuca"),
    ("n04", "Acesso venoso periférico em antebraço direito com sinais de flebite grau 2: hiperemia e edema no trajeto. Cateter retirado.",
     "flebite grau 2 no acesso venoso periférico", "braço vermelho e inchado onde estava o soro"),
    ("n05", "Lesão por pressão estágio 2 em região sacral, 3 cm, leito com tecido de granulação. Mudança de decúbito a cada 2 horas.",
     "lesão por pressão estágio 2 sacral", "ferida na parte de baixo das costas de ficar muito tempo deitado"),
    ("n06", "Paciente apresenta êmese em grande quantidade após a dieta, conteúdo alimentar. Mantida cabeceira elevada a 45 graus.",
     "êmese após a dieta", "vomitou depois de comer"),
    ("n07", "Febre de 38,9 °C às 14h, calafrios. Coletadas hemoculturas e administrada dipirona conforme prescrição.",
     "febre com calafrios e hemoculturas coletadas", "ficou quente e tremendo de frio à tarde"),
    ("n08", "Diurese ausente nas últimas 6 horas, bexiga palpável e dolorosa. Realizado cateterismo vesical de alívio, drenados 650 mL.",
     "retenção urinária com cateterismo vesical de alívio", "não conseguia fazer xixi e a barriga embaixo doía"),
    ("n09", "Constipação intestinal há 4 dias, abdome distendido, ruídos hidroaéreos diminuídos. Orientada ingesta hídrica.",
     "constipação intestinal há 4 dias", "está sem ir ao banheiro faz quatro dias"),
    ("n10", "Diarreia com 5 evacuações líquidas no período, sem sangue. Monitorado balanço hídrico e sinais de desidratação.",
     "diarreia com evacuações líquidas", "intestino solto várias vezes no dia"),
    ("n11", "Paciente desorientado no tempo e no espaço durante a noite, agitação psicomotora, retirou o acesso. Suspeita de delirium.",
     "delirium com agitação psicomotora noturna", "ficou confuso de noite e arrancou o soro"),
    ("n12", "Queda do leito às 3h, sem perda de consciência, escoriação em joelho esquerdo. Grades elevadas e notificação do evento.",
     "queda do leito com escoriação", "caiu da cama de madrugada e ralou o joelho"),
    ("n13", "Dor torácica em aperto, intensidade 8/10, irradiada para membro superior esquerdo. ECG realizado e médico acionado.",
     "dor torácica em aperto irradiada para membro superior esquerdo", "dor forte no peito que vai para o braço"),
    ("n14", "Prurido generalizado e placas urticariformes após início de antibiótico. Infusão suspensa, suspeita de reação alérgica.",
     "placas urticariformes após antibiótico", "coceira no corpo todo e manchas depois do remédio"),
    ("n15", "Edema de membros inferiores 3+/4+, com cacifo. Membros elevados e peso diário solicitado.",
     "edema de membros inferiores com cacifo", "pernas inchadas que afundam quando aperta"),
    ("n16", "Tosse produtiva com secreção amarelada espessa, roncos em base direita. Realizada aspiração de vias aéreas.",
     "tosse produtiva com secreção amarelada", "tossindo e soltando catarro amarelo"),
    ("n17", "Insônia referida há 3 noites, paciente ansioso com o resultado de exame. Oferecida escuta e higiene do sono.",
     "insônia associada a ansiedade", "não consegue dormir de preocupação"),
    ("n18", "Disfagia para sólidos, engasgos durante a refeição. Solicitada avaliação fonoaudiológica e dieta pastosa.",
     "disfagia para sólidos com engasgos", "engasga quando tenta engolir comida"),
    ("n19", "Hematúria macroscópica em sonda vesical de demora, urina cor de vinho. Iniciada irrigação vesical contínua.",
     "hematúria macroscópica na sonda vesical", "sangue no xixi da sonda"),
    ("n20", "Taquicardia sinusal, FC 128 bpm, paciente ansioso e com dor. Analgesia administrada e reavaliação em 30 minutos.",
     "taquicardia sinusal FC 128", "coração acelerado"),
    ("n21", "Bradicardia com FC 44 bpm, paciente sonolento e hipotenso. Monitor cardíaco instalado e equipe acionada.",
     "bradicardia com FC 44", "coração batendo muito devagar"),
    ("n22", "Hipotensão postural ao levantar, PA 88x56 mmHg em pé, tontura. Orientado a levantar em etapas com auxílio.",
     "hipotensão postural com tontura", "fica tonto quando levanta da cama"),
    ("n23", "Cefaleia frontal intensa e fotofobia desde a manhã. Ambiente com pouca luz e analgésico conforme prescrição.",
     "cefaleia frontal com fotofobia", "dor de cabeça na testa e a luz incomoda"),
    ("n24", "Náusea persistente sem vômito, aceitação de 30% da dieta. Antiemético antes das refeições.",
     "náusea persistente com baixa aceitação da dieta", "enjoado e quase não comeu"),
    ("n25", "Dor abdominal em cólica em fossa ilíaca direita, intensidade 7/10, defesa à palpação. Mantido em jejum.",
     "dor abdominal em fossa ilíaca direita com defesa", "dor do lado direito embaixo da barriga"),
    ("n26", "Prurido e eritema em região de fralda, pele macerada. Aplicado creme barreira e trocas mais frequentes.",
     "dermatite associada à incontinência com pele macerada", "assadura na região da fralda"),
    ("n27", "Epistaxe anterior autolimitada após compressão por 10 minutos. Paciente em uso de anticoagulante, comunicado.",
     "epistaxe anterior em uso de anticoagulante", "sangramento pelo nariz"),
    ("n28", "Hiperglicemia de 386 mg/dL, polidipsia e poliúria. Insulina regular conforme escala e nova glicemia em 1 hora.",
     "hiperglicemia 386 com poliúria", "açúcar alto, com muita sede e urinando bastante"),
    ("n29", "Crise convulsiva tônico-clônica com duração de 2 minutos, seguida de sonolência. Paciente lateralizado, via aérea mantida.",
     "crise convulsiva tônico-clônica", "teve um ataque e se debateu"),
    ("n30", "Hipotermia com temperatura axilar de 34,8 °C, extremidades frias. Instalada manta térmica.",
     "hipotermia 34,8 com extremidades frias", "corpo gelado, mãos e pés frios"),
    ("n31", "Dessaturação para 85% durante o banho, cianose de extremidades. Oxigênio aumentado e banho interrompido.",
     "dessaturação com cianose durante o banho", "ficou roxo e sem ar no chuveiro"),
    ("n32", "Infiltração de soro em dorso da mão esquerda, edema frio e pálido ao redor do cateter. Infusão interrompida e membro elevado.",
     "infiltração no acesso venoso com edema frio", "a mão inchou e ficou fria onde corria o soro"),
    ("n33", "Lombalgia mecânica ao mobilizar no leito, intensidade 6/10. Compressa morna e reposicionamento com coxins.",
     "lombalgia mecânica ao mobilizar", "dor nas costas quando mexe na cama"),
    ("n34", "Paciente com tristeza, choro fácil e recusa alimentar. Equipe de psicologia acionada para acompanhamento.",
     "humor deprimido com recusa alimentar", "está triste, chorando e não quer comer"),
    ("n35", "Incontinência urinária noturna, roupa de cama molhada duas vezes. Oferecido papagaio e horários fixos de micção.",
     "incontinência urinária noturna", "molhou a cama à noite"),
    ("n36", "Sialorreia e dificuldade de manejo de secreção oral após AVC. Aspiração de cavidade oral e cabeceira elevada.",
     "sialorreia com dificuldade de manejo de secreção oral", "babando muito depois do derrame"),
    ("n37", "Prurido ocular, hiperemia conjuntival e secreção purulenta bilateral. Higiene ocular com soro fisiológico.",
     "conjuntivite com secreção purulenta", "olho vermelho com remela amarela"),
    ("n38", "Tontura rotatória ao mudar de posição da cabeça, náusea associada. Repouso e grades elevadas.",
     "vertigem rotatória posicional", "sensação de que o quarto está girando"),
    ("n39", "Dor em membro inferior direito com edema assimétrico de panturrilha e empastamento. Suspeita de trombose venosa profunda.",
     "suspeita de trombose venosa profunda em panturrilha", "batata da perna inchada e doendo de um lado só"),
    ("n40", "Hemorragia digestiva alta com hematêmese de 200 mL e melena. Dois acessos calibrosos e reserva de hemoconcentrado.",
     "hemorragia digestiva alta com hematêmese", "vomitou sangue e as fezes estão pretas"),
]


def main():
    base = Path(__file__).parent / "dados"
    base.mkdir(exist_ok=True)
    with open(base / "corpus.jsonl", "w", encoding="utf-8") as f:
        for i, nota, _, _ in ITENS:
            f.write(json.dumps({"id": i, "texto": nota}, ensure_ascii=False) + "\n")
    with open(base / "perguntas.jsonl", "w", encoding="utf-8") as f:
        for i, _, tec, lei in ITENS:
            f.write(json.dumps({"alvo": i, "tipo": "tecnica", "texto": tec}, ensure_ascii=False) + "\n")
            f.write(json.dumps({"alvo": i, "tipo": "leiga", "texto": lei}, ensure_ascii=False) + "\n")
    print(f"{len(ITENS)} evoluções e {2 * len(ITENS)} perguntas em {base}")


if __name__ == "__main__":
    main()
