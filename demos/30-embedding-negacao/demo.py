"""Demo 30: o embedding enxerga o "não"? E a ordem das palavras?

Mede a similaridade do cosseno entre frases sintéticas de enfermagem em português, em três modelos:
  - blink-multilingual-64M (model2vec, estático: soma de vetores de token, sem posição);
  - paraphrase-multilingual-MiniLM-L12-v2 (sentence-transformers, transformer, 384 dimensões);
  - multilingual-e5-small (intfloat, transformer, 384 dimensões, prefixo "query: ").

Para cada modelo:
  1. cosseno afirmação x paráfrase (mesmo sentido), afirmação x negação (sentido oposto),
     afirmação x outro achado (sem relação) e frase x frase invertida (mesmas palavras, papéis trocados);
  2. quantas negações passam do corte de 0,85 (o corte típico citado na aula do bootcamp);
  3. em quantos achados a negação fica MAIS perto da afirmação que a paráfrase;
  4. busca: índice com as 30 paráfrases e as 30 negações; a afirmação é a pergunta.
     Conta quantas vezes o 1º lugar é a negação do próprio achado.

Grava results/saida.txt, results/resultado.json, results/versoes.txt e results/pares.png.
"""
import json
import platform
import time
from importlib.metadata import version
from pathlib import Path

import numpy as np

AQUI = Path(__file__).parent
RES = AQUI / "results"
CORTE = 0.85

MODELOS = [
    ("blink-multilingual-64M (estático)", "model2vec", "minishlab/blink-multilingual-64M", ""),
    ("paraphrase-multilingual-MiniLM-L12-v2", "st", "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2", ""),
    ("multilingual-e5-small", "st", "intfloat/multilingual-e5-small", "query: "),
]


def ler(nome):
    with open(AQUI / "dados" / nome, encoding="utf-8") as f:
        return [json.loads(l) for l in f]


def normaliza(m):
    m = np.asarray(m, dtype=np.float64)
    return m / np.linalg.norm(m, axis=1, keepdims=True)


def cos_pares(a, b):
    """Cosseno linha a linha entre duas matrizes já normalizadas."""
    return np.sum(a * b, axis=1)


def carrega(tipo, nome):
    if tipo == "model2vec":
        from model2vec import StaticModel
        m = StaticModel.from_pretrained(nome)
        return lambda textos: m.encode(textos)
    from sentence_transformers import SentenceTransformer
    m = SentenceTransformer(nome, device="cpu")
    return lambda textos: m.encode(textos, batch_size=32, show_progress_bar=False)


def avalia(encode, prefixo, achados, inversoes):
    p = lambda xs: [prefixo + x for x in xs]
    A = normaliza(encode(p([r["afirmacao"] for r in achados])))
    P = normaliza(encode(p([r["parafrase"] for r in achados])))
    N = normaliza(encode(p([r["negacao"] for r in achados])))
    X = normaliza(encode(p([r["x"] for r in inversoes])))
    Y = normaliza(encode(p([r["y"] for r in inversoes])))
    U = np.roll(A, 1, axis=0)  # afirmação de outro achado: sem relação

    ap, an, au, xy = cos_pares(A, P), cos_pares(A, N), cos_pares(A, U), cos_pares(X, Y)

    # busca: índice = 30 paráfrases + 30 negações; pergunta = afirmação
    indice = np.vstack([P, N])
    s = A @ indice.T
    top1 = s.argmax(axis=1)
    n = len(achados)
    top1_parafrase_certa = int(sum(top1[i] == i for i in range(n)))
    top1_negacao_propria = int(sum(top1[i] == n + i for i in range(n)))
    # posição da negação do próprio achado no ranking (1 = primeiro)
    pos_neg = [int((s[i] > s[i, n + i]).sum()) + 1 for i in range(n)]

    return {
        "cos": {"afirmacao_parafrase": ap.tolist(), "afirmacao_negacao": an.tolist(),
                "afirmacao_outro": au.tolist(), "invertida": xy.tolist()},
        "media": {"afirmacao_parafrase": float(ap.mean()), "afirmacao_negacao": float(an.mean()),
                  "afirmacao_outro": float(au.mean()), "invertida": float(xy.mean())},
        "negacao_acima_do_corte": int((an >= CORTE).sum()),
        "parafrase_acima_do_corte": int((ap >= CORTE).sum()),
        "invertida_acima_do_corte": int((xy >= CORTE).sum()),
        "negacao_mais_perto_que_parafrase": int((an > ap).sum()),
        "busca_top1_parafrase_certa": top1_parafrase_certa,
        "busca_top1_negacao_propria": top1_negacao_propria,
        "busca_negacao_no_top3": int(sum(p <= 3 for p in pos_neg)),
    }


def grafico(res, achados_n, inversoes_n):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    tipos = [("afirmacao_outro", "outro achado\n(sem relação)", "#9AA5B1"),
             ("afirmacao_parafrase", "paráfrase\n(mesmo sentido)", "#2E7D32"),
             ("afirmacao_negacao", "negação\n(sentido oposto)", "#C62828"),
             ("invertida", "ordem invertida\n(sentido trocado)", "#EF6C00")]
    fig, axes = plt.subplots(1, len(res), figsize=(13, 4.8), sharey=True)
    rng = np.random.default_rng(0)
    for ax, (nome, r) in zip(axes, res.items()):
        for k, (chave, rot, cor) in enumerate(tipos):
            v = np.array(r["cos"][chave])
            ax.scatter(k + rng.uniform(-0.18, 0.18, len(v)), v, s=14, color=cor, alpha=0.75)
            ax.hlines(v.mean(), k - 0.3, k + 0.3, color="black", lw=1.6)
        ax.axhline(CORTE, color="#555", ls="--", lw=1)
        ax.text(3.45, CORTE + 0.01, "corte 0,85", ha="right", va="bottom", fontsize=8, color="#555")
        ax.set_xticks(range(len(tipos)), [t[1] for t in tipos], fontsize=8)
        ax.set_title(nome, fontsize=10)
        ax.set_ylim(0, 1.02)
        ax.grid(axis="y", alpha=0.3)
    axes[0].set_ylabel("similaridade do cosseno com a frase original")
    fig.suptitle(f"{achados_n} achados de enfermagem sintéticos e {inversoes_n} pares invertidos · traço preto = média",
                 fontsize=10)
    fig.tight_layout()
    fig.savefig(RES / "pares.png", dpi=130)


def main():
    RES.mkdir(exist_ok=True)
    achados, inversoes = ler("achados.jsonl"), ler("inversoes.jsonl")
    res, tempos = {}, {}
    for nome, tipo, repo, prefixo in MODELOS:
        t0 = time.perf_counter()
        enc = carrega(tipo, repo)
        t1 = time.perf_counter()
        res[nome] = avalia(enc, prefixo, achados, inversoes)
        t2 = time.perf_counter()
        tempos[nome] = {"carga_s": round(t1 - t0, 2), "codificar_s": round(t2 - t1, 3)}
        res[nome]["repo"] = repo

    n, m = len(achados), len(inversoes)
    linhas = [f"Demo 30 · {n} achados (afirmação, paráfrase, negação) e {m} pares invertidos · corte {CORTE}", ""]
    cab = "| modelo | paráfrase | negação | outro achado | invertida | negação >= 0,85 | negação mais perto que a paráfrase | busca: 1º = paráfrase certa | busca: 1º = negação |"
    linhas += [cab, "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for nome, r in res.items():
        md = r["media"]
        linhas.append(
            f"| {nome} | {md['afirmacao_parafrase']:.3f} | {md['afirmacao_negacao']:.3f} | {md['afirmacao_outro']:.3f} | "
            f"{md['invertida']:.3f} | {r['negacao_acima_do_corte']}/{n} | {r['negacao_mais_perto_que_parafrase']}/{n} | "
            f"{r['busca_top1_parafrase_certa']}/{n} | {r['busca_top1_negacao_propria']}/{n} |")
    linhas.append("")
    linhas.append("(colunas 2 a 5: cosseno médio com a frase original)")
    linhas.append("")
    for nome, r in res.items():
        linhas.append(f"{nome}: paráfrase >= 0,85 em {r['parafrase_acima_do_corte']}/{n}; "
                      f"invertida >= 0,85 em {r['invertida_acima_do_corte']}/{m}; "
                      f"negação no top 3 da busca em {r['busca_negacao_no_top3']}/{n}; "
                      f"carga {tempos[nome]['carga_s']} s, codificar {tempos[nome]['codificar_s']} s")
    linhas.append("")
    linhas.append("Achado a achado (cosseno afirmação x paráfrase / afirmação x negação):")
    for i, r in enumerate(achados):
        partes = [f"{res[k]['cos']['afirmacao_parafrase'][i]:.2f}/{res[k]['cos']['afirmacao_negacao'][i]:.2f}" for k in res]
        linhas.append(f"  {r['id']} {r['afirmacao']:<48} " + "  ".join(partes))
    linhas.append("")
    linhas.append("Pares invertidos (cosseno x / y, um por modelo):")
    for i, r in enumerate(inversoes):
        partes = [f"{res[k]['cos']['invertida'][i]:.3f}" for k in res]
        linhas.append(f"  {r['id']} {r['x']:<48} " + "  ".join(partes))
    texto = "\n".join(linhas)
    print(texto)
    (RES / "saida.txt").write_text(texto + "\n", encoding="utf-8")
    with open(RES / "resultado.json", "w", encoding="utf-8") as f:
        json.dump({"corte": CORTE, "tempos": tempos, "modelos": res}, f, ensure_ascii=False, indent=1)

    pk = ["model2vec", "sentence-transformers", "transformers", "torch", "tokenizers", "numpy", "matplotlib"]
    v = [f"Python {platform.python_version()} · {platform.system()} {platform.machine()} · CPU"]
    v += [f"{p}=={version(p)}" for p in pk]
    (RES / "versoes.txt").write_text("\n".join(v) + "\n", encoding="utf-8")
    grafico(res, n, m)


if __name__ == "__main__":
    main()
