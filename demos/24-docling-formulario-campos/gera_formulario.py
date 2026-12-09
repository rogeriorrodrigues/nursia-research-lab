"""Gera uma ficha de admissão de enfermagem SINTÉTICA em PDF com campos AcroForm.

Cada campo tem um rótulo impresso num layout diferente (à esquerda, acima, em duas
linhas, colado no vizinho, à direita de checkbox, legenda abaixo). O gabarito
(rótulo esperado de cada campo) vai pra dados/gabarito.json. Nenhum dado real.
"""
import json
import sys
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

saida = Path(sys.argv[1] if len(sys.argv) > 1 else "dados")
saida.mkdir(parents=True, exist_ok=True)
pdf = saida / "ficha_admissao_sintetica.pdf"

c = canvas.Canvas(str(pdf), pagesize=A4)
W, H = A4
form = c.acroForm
gabarito = []  # (nome do campo, rótulo esperado, layout)


def texto(x, y, s, tam=10, fonte="Helvetica"):
    c.setFont(fonte, tam)
    c.drawString(x, y, s)


def campo(nome, x, y, w, rotulo, layout, valor="", h=16):
    form.textfield(name=nome, x=x, y=y, width=w, height=h, value=valor, borderWidth=0.6,
                   fontName="Helvetica", fontSize=9, forceBorder=True)
    gabarito.append({"campo": nome, "rotulo": rotulo, "layout": layout, "ret": [x, y, x + w, y + h]})


def caixa(nome, x, y, rotulo, layout, marcada=False):
    form.checkbox(name=nome, x=x, y=y, size=12, checked=marcada, buttonStyle="check", borderWidth=0.6)
    gabarito.append({"campo": nome, "rotulo": rotulo, "layout": layout, "ret": [x, y, x + 12, y + 12]})


texto(50, H - 50, "Ficha de admissão de enfermagem (modelo sintético)", 14, "Helvetica-Bold")
texto(50, H - 66, "Documento de teste. Todos os valores são inventados.", 8)

# 1) rótulo à esquerda, na mesma linha (6 campos)
y = H - 105
for i, (rot, val) in enumerate([("Nome social", "Paciente Teste"), ("Leito", "12B"), ("Setor", "Clínica médica"),
                                ("Data de admissão", "07/12/2026"), ("Hora", "14:20"), ("Procedência", "Pronto atendimento")]):
    yy = y - i * 24
    texto(50, yy + 4, rot + ":")
    campo(f"esq_{i}", 160, yy, 200, rot, "esquerda", val)

# 2) rótulo acima do campo (3 campos)
y = H - 270
for i, (rot, val) in enumerate([("Alergias conhecidas", "Nenhuma referida"), ("Medicamentos em uso", "Losartana 50 mg"),
                                ("Queixa principal", "Dispneia aos esforços")]):
    yy = y - i * 40
    texto(50, yy + 20, rot)
    campo(f"acima_{i}", 50, yy, 480, rot, "acima", val)

# 3) rótulo em duas linhas à esquerda (3 campos)
y = H - 420
for i, (l1, l2, val) in enumerate([("Pressão arterial", "(mmHg)", "130/85"), ("Frequência", "cardíaca (bpm)", "88"),
                                   ("Saturação de", "oxigênio (%)", "95")]):
    yy = y - i * 34
    texto(50, yy + 10, l1)
    texto(50, yy - 1, l2)
    campo(f"duas_{i}", 160, yy, 90, f"{l1} {l2}", "duas linhas", val)

# 4) rótulos colados no campo vizinho, mesma linha (3 campos)
yy = H - 540
x = 50
for i, (rot, val) in enumerate([("Peso (kg)", "72"), ("Altura (cm)", "168"), ("IMC", "25,5")]):
    texto(x, yy + 4, rot)
    lw = c.stringWidth(rot, "Helvetica", 10)
    campo(f"colado_{i}", x + lw + 4, yy, 50, rot, "colado", val)
    x = x + lw + 4 + 50 + 6

# 5) checkbox com rótulo à direita (4 campos)
yy = H - 580
x = 50
for i, (rot, marc) in enumerate([("Diabetes", False), ("Hipertensão", True), ("Tabagismo", False), ("Gestante", False)]):
    caixa(f"check_{i}", x, yy, rot, "checkbox", marc)
    texto(x + 16, yy + 2, rot)
    x += 110

# 6) legenda abaixo do campo (2 campos)
yy = H - 650
for i, (rot, xx) in enumerate([("Enfermeiro responsável", 50), ("Registro profissional", 320)]):
    campo(f"abaixo_{i}", xx, yy, 220, rot, "legenda abaixo", "")
    texto(xx, yy - 12, rot, 8)

# 7) rótulo à direita do campo, como unidade (2 campos)
yy = H - 700
for i, (rot, val, xx) in enumerate([("dias de internação prévia", "3", 50), ("horas de jejum", "8", 300)]):
    campo(f"direita_{i}", xx, yy, 30, rot, "direita", val)
    texto(xx + 34, yy + 4, rot)

# 8) rótulo com pontilhado até o campo (2 campos)
yy = H - 730
for i, (rot, val) in enumerate([("Convênio", "Particular"), ("Contato de emergência", "Familiar 1")]):
    y2 = yy - i * 22
    texto(50, y2 + 4, rot + " " + "." * 40)
    campo(f"pontilhado_{i}", 330, y2, 200, rot, "pontilhado", val)

# 9) grade: rótulo da linha à esquerda, turnos no cabeçalho (3 campos, chave esperada = rótulo da linha)
yy = H - 790
for j, turno in enumerate(["Manhã", "Tarde", "Noite"]):
    texto(200 + j * 90, yy + 22, turno)
texto(50, yy + 4, "Temperatura (°C)")
for j, val in enumerate(["36,5", "37,1", "36,8"]):
    campo(f"grade_{j}", 200 + j * 90, yy, 60, "Temperatura (°C)", "grade", val)

c.save()
(saida / "gabarito.json").write_text(json.dumps(gabarito, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"{pdf}: {len(gabarito)} campos")
