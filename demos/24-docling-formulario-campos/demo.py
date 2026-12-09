"""Docling 2.157.0: rótulo de cada campo de formulário PDF, modo geometric x classifier.

Converte a ficha sintética (gera_formulario.py) com extract_form_fields ligado, OCR
desligado, nos dois modos de form_field_keying, e compara a chave que o Docling
escolheu com o gabarito. Grava results/.
"""
import json
import re
import statistics
import sys
import time
from importlib.metadata import version
from pathlib import Path

from docling.datamodel.base_models import InputFormat
from docling.datamodel.pipeline_options import PdfPipelineOptions
from docling.document_converter import DocumentConverter, PdfFormatOption
from docling_core.types.doc.items.form import FieldItem

AQUI = Path(__file__).parent
PDF = AQUI / "dados" / "ficha_admissao_sintetica.pdf"
GAB = json.loads((AQUI / "dados" / "gabarito.json").read_text(encoding="utf-8"))
RES = AQUI / "results"
REPETICOES = 5


def norm(s: str) -> str:
    """Compara sem caixa, espaço duplo e ':' final. Pontilhado conta como diferença."""
    return re.sub(r"\s+", " ", s).strip().rstrip(":").strip().lower()


def sem_pontilhado(s: str) -> str:
    return norm(re.sub(r"\.{3,}", " ", s))


def extrai(doc):
    """Uma linha por FieldItem: chave, dica, valor e o retângulo do valor."""
    itens = []
    for it, _ in doc.iterate_items(with_groups=True):
        if not isinstance(it, FieldItem):
            continue
        chave = dica = valor = ""
        bbox = None
        for ref in it.children:
            x = ref.resolve(doc)
            rot = x.label.value
            if rot == "field_key":
                chave = x.text
            elif rot == "field_hint":
                dica = x.text
            elif rot == "field_value":
                valor = x.text
                if x.prov:
                    b = x.prov[0].bbox
                    bbox = (b.l, b.b, b.r, b.t)
        itens.append({"chave": chave, "dica": dica, "valor": valor, "bbox": bbox})
    return itens


def casa(itens):
    """Liga cada campo do gabarito ao item cujo valor está dentro do retângulo do widget."""
    linhas = []
    for g in GAB:
        x0, y0, x1, y1 = g["ret"]
        achado = None
        for it in itens:
            if it["bbox"] is None:
                continue
            cx = (it["bbox"][0] + it["bbox"][2]) / 2
            cy = (it["bbox"][1] + it["bbox"][3]) / 2
            if x0 - 3 <= cx <= x1 + 3 and y0 - 3 <= cy <= y1 + 3:
                achado = it
                break
        chave = achado["chave"] if achado else None
        dica = achado["dica"] if achado else None
        esperado = norm(g["rotulo"])
        certo = chave is not None and norm(chave) == esperado
        certo_frouxo = chave is not None and sem_pontilhado(chave) == esperado
        # na grade, vale também a chave do turno com o rótulo da linha como dica
        if g["layout"] == "grade" and dica and norm(dica) == esperado:
            certo = certo_frouxo = True
        linhas.append({**{k: g[k] for k in ("campo", "layout", "rotulo")}, "chave": chave, "dica": dica,
                       "certo": certo, "certo_sem_pontilhado": certo_frouxo})
    return linhas


def roda(modo):
    opts = PdfPipelineOptions(do_ocr=False, extract_form_fields=True, form_field_keying=modo)
    conv = DocumentConverter(format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=opts)})
    conv.convert(PDF)  # aquecimento: baixa e carrega os modelos
    tempos, itens = [], None
    for _ in range(REPETICOES):
        t = time.perf_counter()
        r = conv.convert(PDF)
        tempos.append((time.perf_counter() - t) * 1000)
        itens = extrai(r.document)
    return casa(itens), statistics.median(tempos), len(itens)


def main():
    RES.mkdir(exist_ok=True)
    saida = {"versoes": {p: version(p) for p in ("docling", "docling-slim", "docling-core", "docling-parse", "torch")},
             "campos": len(GAB), "repeticoes": REPETICOES, "modos": {}}
    for modo in ("geometric", "classifier"):
        linhas, med, n = roda(modo)
        saida["modos"][modo] = {"certos": sum(l["certo"] for l in linhas),
                                "certos_sem_pontilhado": sum(l["certo_sem_pontilhado"] for l in linhas),
                                "sem_chave": sum(l["chave"] in (None, "") for l in linhas),
                                "itens_extraidos": n, "mediana_ms_conversao": round(med, 1), "campos": linhas}
    (RES / "resultado.json").write_text(json.dumps(saida, ensure_ascii=False, indent=1), encoding="utf-8")

    g, c = saida["modos"]["geometric"], saida["modos"]["classifier"]
    out = [f"docling {saida['versoes']['docling']} · {len(GAB)} campos AcroForm sintéticos · OCR desligado",
           "",
           f"{'modo':<11} | {'rótulo certo':>12} | {'certo ignorando pontilhado':>26} | {'sem chave':>9} | mediana por conversão",
           f"{'geometric':<11} | {g['certos']:>9} /{len(GAB)} | {g['certos_sem_pontilhado']:>23} /{len(GAB)} | {g['sem_chave']:>9} | {g['mediana_ms_conversao']} ms",
           f"{'classifier':<11} | {c['certos']:>9} /{len(GAB)} | {c['certos_sem_pontilhado']:>23} /{len(GAB)} | {c['sem_chave']:>9} | {c['mediana_ms_conversao']} ms",
           "",
           "Por layout (geometric / classifier):"]
    layouts = list(dict.fromkeys(x["layout"] for x in GAB))
    for lay in layouts:
        gl = [x for x in g["campos"] if x["layout"] == lay]
        cl = [x for x in c["campos"] if x["layout"] == lay]
        out.append(f"  {lay:<15} {sum(x['certo'] for x in gl)}/{len(gl)}  /  {sum(x['certo'] for x in cl)}/{len(cl)}")
    out.append("")
    out.append("Campos em que os modos discordam:")
    for a, b in zip(g["campos"], c["campos"]):
        if a["certo"] != b["certo"] or a["chave"] != b["chave"]:
            out.append(f"  {a['campo']:<13} esperado {a['rotulo']!r}: geometric {a['chave']!r}"
                       f"{' (dica ' + repr(a['dica']) + ')' if a['dica'] else ''} · classifier {b['chave']!r}"
                       f"{' (dica ' + repr(b['dica']) + ')' if b['dica'] else ''}")
    texto = "\n".join(out) + "\n"
    (RES / "saida.txt").write_text(texto, encoding="utf-8")
    print(texto)


if __name__ == "__main__":
    sys.exit(main())
