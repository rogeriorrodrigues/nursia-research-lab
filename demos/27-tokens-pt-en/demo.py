"""Conta tokens do MESMO conteúdo em português e em inglês, em três tokenizadores.

- cl100k_base e o200k_base: codificações do tiktoken (OpenAI, MIT).
- Qwen2.5: tokenizador aberto (Apache 2.0), arquivo tokenizer.json numa revisão fixa do Hugging Face.

Saída: results/saida.txt e results/resultado.json. Nada de modelo, só contagem.
"""
import hashlib
import json
import sys
import urllib.request
from importlib.metadata import version
from pathlib import Path

import tiktoken
from tokenizers import Tokenizer

from textos import CURTOS, PARES

AQUI = Path(__file__).parent
RES = AQUI / "results"
QWEN_REPO = "Qwen/Qwen2.5-0.5B"
QWEN_REV = "060db6499f32faf8b98477b0a26969ef7d8b9987"
QWEN_URL = f"https://huggingface.co/{QWEN_REPO}/resolve/{QWEN_REV}/tokenizer.json"
CACHE = Path.home() / ".cache" / "nursia-demo27"


def carrega_qwen():
    """Baixa o tokenizer.json uma vez (cerca de 7 MB, fica fora do repositório)."""
    arq = CACHE / f"qwen2.5-{QWEN_REV[:8]}-tokenizer.json"
    if not arq.exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(QWEN_URL, arq)
    sha = hashlib.sha256(arq.read_bytes()).hexdigest()
    return Tokenizer.from_file(str(arq)), sha


def contadores():
    cl = tiktoken.get_encoding("cl100k_base")
    o2 = tiktoken.get_encoding("o200k_base")
    qw, sha = carrega_qwen()
    return {
        "cl100k_base": lambda t: len(cl.encode(t)),
        "o200k_base": lambda t: len(o2.encode(t)),
        "qwen2.5": lambda t: len(qw.encode(t, add_special_tokens=False).ids),
    }, sha


def main():
    conta, sha_qwen = contadores()
    toks = list(conta)
    linhas, pares = [], []
    for p in PARES:
        item = {"id": p["id"], "tipo": p["tipo"],
                "chars_pt": len(p["pt"]), "chars_en": len(p["en"]),
                "palavras_pt": len(p["pt"].split()), "palavras_en": len(p["en"].split())}
        for t in toks:
            item[f"{t}_pt"] = conta[t](p["pt"])
            item[f"{t}_en"] = conta[t](p["en"])
            item[f"{t}_razao"] = round(item[f"{t}_pt"] / item[f"{t}_en"], 2)
        pares.append(item)

    # totais por grupo
    def soma(grupo, chave):
        return sum(i[chave] for i in pares if i["tipo"] in grupo)

    grupos = {"tudo": {"prosa", "nota clínica", "JSON", "SQL"},
              "texto livre (prosa + nota)": {"prosa", "nota clínica"},
              "estruturado (JSON + SQL)": {"JSON", "SQL"}}
    totais = {}
    for g, tipos in grupos.items():
        totais[g] = {}
        for t in toks:
            pt, en = soma(tipos, f"{t}_pt"), soma(tipos, f"{t}_en")
            totais[g][t] = {"pt": pt, "en": en, "razao": round(pt / en, 2),
                            "extra_pct": round(100 * (pt - en) / en, 1)}

    # o200k contra cl100k, no mesmo texto
    troca = {}
    for lado in ("pt", "en"):
        a = sum(i[f"cl100k_base_{lado}"] for i in pares)
        b = sum(i[f"o200k_base_{lado}"] for i in pares)
        troca[lado] = {"cl100k": a, "o200k": b, "corte_pct": round(100 * (a - b) / a, 1)}

    # densidade: tokens por caractere (o200k), por tipo, só PT
    dens = {}
    for tipo in ("prosa", "nota clínica", "JSON", "SQL"):
        ch = soma({tipo}, "chars_pt")
        dens[tipo] = {t: round(soma({tipo}, f"{t}_pt") / ch, 3) for t in toks}

    curtos = []
    for pt, en in CURTOS:
        curtos.append({"pt": pt, "en": en, **{f"{t}_pt": conta[t](pt) for t in toks},
                       **{f"{t}_en": conta[t](en) for t in toks}})

    # como o texto é cortado (pra explicar o que é token)
    pedacos = {}
    for nome in ("cl100k_base", "o200k_base"):
        enc = tiktoken.get_encoding(nome)
        pedacos[nome] = {txt: [enc.decode_single_token_bytes(x).decode("utf-8", "replace") for x in enc.encode(txt)]
                         for txt in ("saturação de oxigênio", "oxygen saturation")}

    # escala: 1.000 notas de enfermagem por dia, só entrada
    nota = next(i for i in pares if i["id"] == "nota_enfermagem")
    escala = {t: {"pt_dia": nota[f"{t}_pt"] * 1000, "en_dia": nota[f"{t}_en"] * 1000} for t in toks}

    versoes = {"python": sys.version.split()[0], "tiktoken": version("tiktoken"),
               "tokenizers": version("tokenizers"),
               "qwen_tokenizer": f"{QWEN_REPO}@{QWEN_REV}", "qwen_tokenizer_sha256": sha_qwen}
    res = {"versoes": versoes, "pares": pares, "totais": totais, "troca_cl100k_o200k": troca,
           "tokens_por_caractere_pt": dens, "curtos": curtos, "pedacos": pedacos, "escala_1000_notas": escala}
    RES.mkdir(exist_ok=True)
    (RES / "resultado.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")

    out = []
    w = out.append
    w("Tokens do mesmo conteúdo em PT-BR e EN")
    w(f"tiktoken {versoes['tiktoken']} · tokenizers {versoes['tokenizers']} · Qwen2.5 tokenizer @{QWEN_REV[:8]}")
    w("")
    w(f"{'texto':<18}{'tipo':<13}{'chars PT/EN':>13}" + "".join(f"{t:>22}" for t in toks))
    for i in pares:
        w(f"{i['id']:<18}{i['tipo']:<13}{str(i['chars_pt'])+'/'+str(i['chars_en']):>13}" +
          "".join(f"{str(i[t+'_pt'])+'/'+str(i[t+'_en'])+' = '+format(i[t+'_razao'],'.2f')+'x':>22}" for t in toks))
    w("")
    for g in grupos:
        w(f"[{g}] PT/EN: " + " · ".join(
            f"{t} {totais[g][t]['pt']}/{totais[g][t]['en']} = {totais[g][t]['razao']:.2f}x (+{totais[g][t]['extra_pct']}%)"
            for t in toks))
    w("")
    for lado in ("pt", "en"):
        x = troca[lado]
        w(f"cl100k -> o200k ({lado.upper()}): {x['cl100k']} -> {x['o200k']} tokens, corte de {x['corte_pct']}%")
    w("")
    w("tokens por caractere (PT): " + " · ".join(
        f"{tipo}: " + "/".join(f"{dens[tipo][t]:.3f}" for t in toks) for tipo in dens) + "  (cl100k/o200k/qwen)")
    w("")
    w("exemplos curtos (tokens PT | EN):")
    for c in curtos:
        w(f"  {c['pt']!r:<26} | {c['en']!r:<24} " + " · ".join(
            f"{t} {c[t+'_pt']}|{c[t+'_en']}" for t in toks))
    w("")
    for nome, d in pedacos.items():
        w(f"{nome}: " + " | ".join(f"{k!r} -> {v}" for k, v in d.items()))
    w("")
    w("1.000 notas de enfermagem por dia (só entrada): " + " · ".join(
        f"{t} {escala[t]['pt_dia']:,} PT vs {escala[t]['en_dia']:,} EN".replace(",", ".") for t in toks))
    texto = "\n".join(out)
    (RES / "saida.txt").write_text(texto + "\n", encoding="utf-8")
    print(texto)


if __name__ == "__main__":
    main()
