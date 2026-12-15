"""Pares de texto PT-BR / EN com o MESMO conteúdo, escritos pra esta demo.

Tudo sintético: nenhum paciente real, nomes fictícios óbvios, sem documento de identificação.
Cada par tem um tipo (prosa, nota clínica, JSON, SQL) pra comparar a densidade de tokens.
"""

PARES = [
    {
        "id": "prompt_sistema",
        "tipo": "prosa",
        "pt": (
            "Você é um tutor de raciocínio clínico para estudantes de enfermagem. "
            "Use o método socrático: faça uma pergunta por vez e não entregue a resposta pronta. "
            "Baseie-se apenas no prontuário do caso, que está em FHIR R4. "
            "Se a informação não estiver no prontuário, diga que falta evidência. "
            "Nunca invente sinais vitais, exames ou medicamentos. "
            "Quando o estudante errar, aponte qual dado do prontuário contradiz a hipótese dele "
            "e peça que ele reveja o raciocínio. "
            "Responda em português do Brasil, com frases curtas e linguagem simples."
        ),
        "en": (
            "You are a clinical reasoning tutor for nursing students. "
            "Use the Socratic method: ask one question at a time and do not hand over the answer. "
            "Rely only on the case record, which is in FHIR R4. "
            "If the information is not in the record, say that evidence is missing. "
            "Never make up vital signs, tests or medications. "
            "When the student is wrong, point out which data in the record contradicts their hypothesis "
            "and ask them to review their reasoning. "
            "Answer in Brazilian Portuguese, with short sentences and plain language."
        ),
    },
    {
        "id": "nota_enfermagem",
        "tipo": "nota clínica",
        "pt": (
            "Evolução de enfermagem, plantão noturno. Paciente Ana Teste, 67 anos, internada por "
            "pneumonia adquirida na comunidade, terceiro dia de antibioticoterapia endovenosa. "
            "Consciente, orientada, refere dispneia aos médios esforços e tosse produtiva com "
            "secreção amarelada. Sinais vitais às 22h: pressão arterial 128/76 mmHg, frequência "
            "cardíaca 94 bpm, frequência respiratória 24 irpm, temperatura axilar 37,9 °C, "
            "saturação de oxigênio 91% em ar ambiente. Instalado cateter nasal de oxigênio a 2 L/min, "
            "com saturação de 95% após 15 minutos. Acesso venoso periférico em membro superior "
            "esquerdo, sem sinais flogísticos. Aceitou parcialmente a dieta. Diurese espontânea, "
            "sem queixas. Mantida cabeceira elevada a 30 graus. Comunicado ao médico plantonista."
        ),
        "en": (
            "Nursing progress note, night shift. Patient Ana Teste, 67 years old, admitted for "
            "community-acquired pneumonia, third day of intravenous antibiotic therapy. "
            "Alert, oriented, reports dyspnea on moderate exertion and productive cough with "
            "yellowish sputum. Vital signs at 10 pm: blood pressure 128/76 mmHg, heart rate "
            "94 bpm, respiratory rate 24 breaths/min, axillary temperature 37.9 °C, "
            "oxygen saturation 91% on room air. Nasal cannula oxygen started at 2 L/min, "
            "with saturation of 95% after 15 minutes. Peripheral venous access in the left "
            "upper limb, no signs of inflammation. Partially accepted the diet. Spontaneous "
            "voiding, no complaints. Head of bed kept elevated at 30 degrees. On-call physician notified."
        ),
    },
    {
        "id": "passagem_plantao",
        "tipo": "nota clínica",
        "pt": (
            "Passagem de plantão, leito 12. Paciente João Exemplo, 54 anos, pós-operatório imediato "
            "de colecistectomia por videolaparoscopia. Dor 3 em 10, controlada com dipirona às 18h. "
            "Curativos limpos e secos. Deambulou com auxílio até o banheiro. Glicemia capilar de 142 mg/dL "
            "às 20h, sem necessidade de insulina conforme prescrição. Jejum liberado para dieta líquida. "
            "Atenção: alergia a penicilina registrada no prontuário. Próxima medicação às 0h."
        ),
        "en": (
            "Shift handover, bed 12. Patient João Exemplo, 54 years old, immediate postoperative period "
            "after laparoscopic cholecystectomy. Pain 3 out of 10, controlled with dipyrone at 6 pm. "
            "Dressings clean and dry. Walked to the bathroom with assistance. Capillary blood glucose of "
            "142 mg/dL at 8 pm, no insulin needed per prescription. Fasting lifted for a liquid diet. "
            "Attention: penicillin allergy recorded in the chart. Next medication at midnight."
        ),
    },
    {
        "id": "pergunta_aluno",
        "tipo": "prosa",
        "pt": (
            "Professor, a saturação da paciente caiu para 91% e a frequência respiratória subiu. "
            "Isso já indica piora da pneumonia ou pode ser só o esforço de ir ao banheiro? "
            "Que outro dado do prontuário eu deveria olhar antes de chamar o médico?"
        ),
        "en": (
            "Professor, the patient's saturation dropped to 91% and her respiratory rate went up. "
            "Does that already point to a worsening pneumonia, or could it just be the effort of going "
            "to the bathroom? What other data in the record should I check before calling the physician?"
        ),
    },
    {
        "id": "fhir_observation",
        "tipo": "JSON",
        "pt": (
            '{"resourceType": "Observation", "id": "spo2-ana-teste-001", "status": "final", '
            '"category": [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/observation-category", '
            '"code": "vital-signs", "display": "Sinais vitais"}]}], '
            '"code": {"coding": [{"system": "http://loinc.org", "code": "59408-5", '
            '"display": "Saturação de oxigênio no sangue arterial por oximetria de pulso"}], '
            '"text": "Saturação de oxigênio"}, '
            '"subject": {"reference": "Patient/ana-teste", "display": "Ana Teste"}, '
            '"effectiveDateTime": "2026-12-01T22:00:00-03:00", '
            '"valueQuantity": {"value": 91, "unit": "%", "system": "http://unitsofmeasure.org", "code": "%"}, '
            '"note": [{"text": "Em ar ambiente, paciente em repouso no leito."}]}'
        ),
        "en": (
            '{"resourceType": "Observation", "id": "spo2-ana-teste-001", "status": "final", '
            '"category": [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/observation-category", '
            '"code": "vital-signs", "display": "Vital Signs"}]}], '
            '"code": {"coding": [{"system": "http://loinc.org", "code": "59408-5", '
            '"display": "Oxygen saturation in Arterial blood by Pulse oximetry"}], '
            '"text": "Oxygen saturation"}, '
            '"subject": {"reference": "Patient/ana-teste", "display": "Ana Teste"}, '
            '"effectiveDateTime": "2026-12-01T22:00:00-03:00", '
            '"valueQuantity": {"value": 91, "unit": "%", "system": "http://unitsofmeasure.org", "code": "%"}, '
            '"note": [{"text": "On room air, patient resting in bed."}]}'
        ),
    },
    {
        "id": "sql_consulta",
        "tipo": "SQL",
        "pt": (
            "-- pacientes com saturação abaixo de 92% nas últimas 24 horas\n"
            "SELECT p.nome, o.valor, o.data_hora\n"
            "FROM observacoes o\n"
            "JOIN pacientes p ON p.id = o.paciente_id\n"
            "WHERE o.codigo_loinc = '59408-5'\n"
            "  AND o.valor < 92\n"
            "  AND o.data_hora >= NOW() - INTERVAL '24 hours'\n"
            "ORDER BY o.valor ASC;"
        ),
        "en": (
            "-- patients with saturation below 92% in the last 24 hours\n"
            "SELECT p.name, o.value, o.date_time\n"
            "FROM observations o\n"
            "JOIN patients p ON p.id = o.patient_id\n"
            "WHERE o.loinc_code = '59408-5'\n"
            "  AND o.value < 92\n"
            "  AND o.date_time >= NOW() - INTERVAL '24 hours'\n"
            "ORDER BY o.value ASC;"
        ),
    },
]

# Exemplos curtos que costumam aparecer em aula de tokens (checagem pontual).
CURTOS = [
    ("São Paulo", "New York"),
    ("Engenharia de Dados", "Data Engineering"),
    ("saturação de oxigênio", "oxygen saturation"),
    ("evolução de enfermagem", "nursing progress note"),
]
