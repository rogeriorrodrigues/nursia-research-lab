"""Demo 28: busca em evolução de enfermagem em português, sem GPU.

Compara, nas mesmas 40 evoluções sintéticas e 80 perguntas:
  - BM25 (implementação de referência, sem stemming);
  - shimmer-multilingual (modelo esparso do model2vec 0.13.0, vendido como substituto do BM25);
  - blink-multilingual-64M (embedding denso estático do model2vec);
  - híbrido BM25 + denso por Reciprocal Rank Fusion (RRF, k=60).

Métricas por tipo de pergunta (técnica e leiga): acerto no 1º lugar, nos 3 primeiros e MRR.
Grava results/saida.txt, results/resultado.json, results/versoes.txt e results/acertos.png.
"""
import json
import math
import platform
import re
import time
import unicodedata
from collections import Counter
from importlib.metadata import version
from pathlib import Path

import numpy as np

AQUI = Path(__file__).parent
RES = AQUI / "results"
SPARSE = "minishlab/shimmer-multilingual"
DENSO = "minishlab/blink-multilingual-64M"

STOP = set("""a o as os um uma de da do das dos em no na nos nas por para pra com sem e ou que
ao à às se foi está esta é ser após até há mais muito muita conforme quando onde""".split())


def tokens(texto):
    t = unicodedata.normalize("NFC", texto.lower())
    return [w for w in re.findall(r"\w+", t) if w not in STOP]


class BM25:
    """Okapi BM25 clássico (k1=1.5, b=0.75), o baseline que a maioria dos RAG usa."""

    def __init__(self, docs, k1=1.5, b=0.75):
        self.k1, self.b = k1, b
        self.docs = [Counter(tokens(d)) for d in docs]
        self.lens = np.array([sum(c.values()) for c in self.docs], dtype=float)
        self.avg = self.lens.mean()
        n = len(docs)
        df = Counter(w for c in self.docs for w in c)
        self.idf = {w: math.log(1 + (n - f + 0.5) / (f + 0.5)) for w, f in df.items()}

    def scores(self, query):
        out = np.zeros(len(self.docs))
        for w in tokens(query):
            if w not in self.idf:
                continue
            for j, c in enumerate(self.docs):
                tf = c.get(w, 0)
                if tf:
                    out[j] += self.idf[w] * tf * (self.k1 + 1) / (
                        tf + self.k1 * (1 - self.b + self.b * self.lens[j] / self.avg))
        return out


def rank_de(scores, so_positivos=True):
    """Ordem dos docs, da maior pontuação pra menor.
    Busca por índice (BM25, esparso): doc com zero não é devolvido, como num índice invertido
    de verdade, e pergunta sem palavra em comum volta vazia.
    Busca densa (so_positivos=False): devolve todos os docs, mesmo com cosseno negativo."""
    ordem = np.argsort(-scores, kind="stable")
    return [int(j) for j in ordem if (scores[j] > 0 or not so_positivos)]


def rrf(n, *ordens, k=60):
    s = np.zeros(n)
    for ordem in ordens:
        for pos, j in enumerate(ordem):
            s[j] += 1.0 / (k + pos + 1)
    return s


def metricas(posicoes):
    """posicoes: 1 = primeiro lugar; None = a nota certa não voltou (conta como erro, MRR 0)."""
    p = np.array([x if x else 10**9 for x in posicoes], dtype=float)
    return {"top1": int((p == 1).sum()), "top3": int((p <= 3).sum()),
            "mrr": round(float((1.0 / p).mean()), 3), "n": len(p),
            "nao_voltou": sum(1 for x in posicoes if not x)}


def tamanho_modelo(repo):
    from huggingface_hub import scan_cache_dir
    for r in scan_cache_dir().repos:
        if r.repo_id == repo:
            return r.size_on_disk
    return None


def main():
    from model2vec import StaticModel
    from model2vec.sparse import SparseStaticModel

    corpus = [json.loads(l) for l in open(AQUI / "dados/corpus.jsonl", encoding="utf-8")]
    perguntas = [json.loads(l) for l in open(AQUI / "dados/perguntas.jsonl", encoding="utf-8")]
    ids = [d["id"] for d in corpus]
    textos = [d["texto"] for d in corpus]
    qs = [p["texto"] for p in perguntas]

    # Sobreposição lexical: quantas palavras de conteúdo a pergunta divide com a nota-alvo.
    alvo_tok = {d["id"]: set(tokens(d["texto"])) for d in corpus}
    for p in perguntas:
        p["palavras_em_comum"] = sorted(set(tokens(p["texto"])) & alvo_tok[p["alvo"]])

    tempos = {}
    t = time.perf_counter(); bm = BM25(textos)
    s_bm = np.array([bm.scores(q) for q in qs]); tempos["bm25"] = time.perf_counter() - t

    t = time.perf_counter(); sp = SparseStaticModel.from_pretrained(SPARSE); tempos["carga_sparse"] = time.perf_counter() - t
    sp.encode_query(["aquecimento"])
    t = time.perf_counter()
    D = sp.encode_document(textos); Q = sp.encode_query(qs)
    s_sp = (Q @ D.T).toarray(); tempos["sparse"] = time.perf_counter() - t

    t = time.perf_counter(); dn = StaticModel.from_pretrained(DENSO); tempos["carga_denso"] = time.perf_counter() - t
    dn.encode(["aquecimento"])  # 1ª chamada inicializa o backend; não entra no tempo
    t = time.perf_counter()
    De = dn.encode(textos); Qe = dn.encode(qs)
    De /= np.linalg.norm(De, axis=1, keepdims=True); Qe /= np.linalg.norm(Qe, axis=1, keepdims=True)
    s_dn = Qe @ De.T; tempos["denso"] = time.perf_counter() - t

    metodos = {"BM25": s_bm, "shimmer (esparso)": s_sp, "blink (denso)": s_dn}
    ordens = {m: [rank_de(s[i], so_positivos=(m != "blink (denso)")) for i in range(len(qs))]
              for m, s in metodos.items()}
    ordens["híbrido BM25 + denso (RRF)"] = [
        rank_de(rrf(len(ids), ordens["BM25"][i], ordens["blink (denso)"][i])) for i in range(len(qs))]

    resultado = {"metodos": {}, "perguntas": []}
    for m, ords in ordens.items():
        por_tipo = {"tecnica": [], "leiga": []}
        for i, p in enumerate(perguntas):
            j = ids.index(p["alvo"])
            pos = ords[i].index(j) + 1 if j in ords[i] else None
            por_tipo[p["tipo"]].append(pos)
            p.setdefault("posicao", {})[m] = pos
            p.setdefault("primeiro", {})[m] = ids[ords[i][0]] if ords[i] else None
        resultado["metodos"][m] = {t: metricas(v) for t, v in por_tipo.items()}
        resultado["metodos"][m]["todas"] = metricas(por_tipo["tecnica"] + por_tipo["leiga"])

    # Perguntas que o BM25 não consegue nem pontuar (nenhuma palavra em comum com nenhuma nota).
    zerados = {t: int(sum(1 for i, p in enumerate(perguntas) if p["tipo"] == t and s_bm[i].max() == 0))
               for t in ("tecnica", "leiga")}
    sem_comum = {t: sum(1 for p in perguntas if p["tipo"] == t and not p["palavras_em_comum"])
                 for t in ("tecnica", "leiga")}
    sp_zero = {t: int(sum(1 for i, p in enumerate(perguntas) if p["tipo"] == t and s_sp[i].max() == 0))
               for t in ("tecnica", "leiga")}

    resultado["perguntas"] = perguntas
    resultado["bm25_sem_pontuacao"] = zerados
    resultado["shimmer_sem_pontuacao"] = sp_zero
    resultado["leigas_sem_palavra_em_comum_com_alvo"] = sem_comum
    resultado["tempos_s"] = {k: round(v, 3) for k, v in tempos.items()}
    resultado["tamanho_em_disco_bytes"] = {SPARSE: tamanho_modelo(SPARSE), DENSO: tamanho_modelo(DENSO)}
    resultado["vocab_esparso"] = int(D.shape[1])
    resultado["dim_denso"] = int(De.shape[1])

    # Saída legível
    L = []
    L.append(f"Demo 28 · {len(corpus)} evoluções sintéticas, {len(perguntas)} perguntas "
             f"({len(perguntas)//2} técnicas, {len(perguntas)//2} leigas)")
    L.append("")
    L.append(f"{'método':30} | {'técnica top1':>12} {'top3':>5} {'MRR':>6} | {'leiga top1':>10} {'top3':>5} {'MRR':>6} | {'todas top1':>10} {'MRR':>6}")
    for m, r in resultado["metodos"].items():
        a, b, c = r["tecnica"], r["leiga"], r["todas"]
        L.append(f"{m:30} | {a['top1']:>9}/{a['n']} {a['top3']:>5} {a['mrr']:>6.3f} | "
                 f"{b['top1']:>7}/{b['n']} {b['top3']:>5} {b['mrr']:>6.3f} | {c['top1']:>7}/{c['n']} {c['mrr']:>6.3f}")
    L.append("('-' ou 'não voltou' = a nota certa não apareceu no resultado; conta como erro)")
    L.append("Nota certa fora do resultado: " + ", ".join(
        f"{m} {r['tecnica']['nao_voltou']}+{r['leiga']['nao_voltou']}" for m, r in resultado["metodos"].items()) + " (técnica+leiga)")
    L.append("")
    L.append(f"Perguntas leigas sem nenhuma palavra de conteúdo em comum com a nota-alvo: {sem_comum['leiga']} de 40")
    L.append(f"Perguntas em que o BM25 deu zero pra todas as notas: técnicas {zerados['tecnica']}, leigas {zerados['leiga']}")
    L.append(f"Perguntas em que o shimmer deu zero pra todas as notas: técnicas {sp_zero['tecnica']}, leigas {sp_zero['leiga']}")
    L.append("")
    L.append("Tempo (s, CPU, 40 notas + 80 perguntas, modelo já baixado): " +
             ", ".join(f"{k} {v:.3f}" for k, v in resultado["tempos_s"].items()))
    L.append("Tamanho em disco (cache do Hugging Face): " +
             ", ".join(f"{k} {v/1e6:.1f} MB" for k, v in resultado["tamanho_em_disco_bytes"].items() if v))
    L.append(f"Vocabulário do esparso: {resultado['vocab_esparso']} · dimensão do denso: {resultado['dim_denso']}")
    L.append("")
    L.append("Perguntas leigas: posição da nota certa (BM25 / shimmer / blink / híbrido)")
    for p in perguntas:
        if p["tipo"] == "leiga":
            pos = p["posicao"]
            L.append(f"  {p['alvo']} {p['texto'][:52]:52} " +
                     " / ".join(str(pos[m] or "-") for m in ordens) +
                     (f"   em comum: {', '.join(p['palavras_em_comum'])}" if p["palavras_em_comum"] else ""))
    txt = "\n".join(L)
    print(txt)
    RES.mkdir(exist_ok=True)
    (RES / "saida.txt").write_text(txt + "\n", encoding="utf-8")
    (RES / "resultado.json").write_text(json.dumps(resultado, ensure_ascii=False, indent=1), encoding="utf-8")

    vers = [f"python {platform.python_version()}", f"sistema {platform.system()} {platform.machine()}"]
    for pkg in ("model2vec", "model2vec-rs", "tokenizers", "huggingface_hub", "numpy", "scipy", "matplotlib"):
        vers.append(f"{pkg} {version(pkg)}")
    vers += [f"modelo esparso {SPARSE}", f"modelo denso {DENSO}"]
    (RES / "versoes.txt").write_text("\n".join(vers) + "\n", encoding="utf-8")

    grafico(resultado)


def grafico(res):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    nomes = list(res["metodos"])
    tec = [res["metodos"][m]["tecnica"]["top1"] for m in nomes]
    lei = [res["metodos"][m]["leiga"]["top1"] for m in nomes]
    fig, ax = plt.subplots(figsize=(10, 5.4), dpi=120)
    y = np.arange(len(nomes))
    h = 0.38
    b1 = ax.barh(y - h / 2, tec, h, color="#2B6CB0", label="pergunta com o termo técnico")
    b2 = ax.barh(y + h / 2, lei, h, color="#DD6B20", label="pergunta em linguagem leiga")
    for bars in (b1, b2):
        for r in bars:
            ax.text(r.get_width() + 0.5, r.get_y() + r.get_height() / 2, f"{int(r.get_width())} de 40",
                    va="center", fontsize=10)
    ax.set_yticks(y, nomes)
    ax.invert_yaxis()
    ax.set_xlim(0, 46)
    ax.set_xlabel("perguntas com a nota certa em 1º lugar (de 40)")
    ax.set_title("Busca em 40 evoluções de enfermagem sintéticas, CPU, sem GPU", loc="left", fontsize=12)
    ax.legend(loc="lower left", bbox_to_anchor=(0, -0.28), ncol=2, frameon=False)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    fig.text(0.01, 0.01, "model2vec 0.13.0 · shimmer-multilingual · blink-multilingual-64M · BM25 k1=1,5 b=0,75 · nursia-research-lab/demos/28",
             fontsize=8, color="#555")
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    fig.savefig(RES / "acertos.png")
    print("gráfico: results/acertos.png")


if __name__ == "__main__":
    main()
