"""Demo 33: pra onde o pronome olha? Atenção de ele/ela em frases de enfermagem.

Mede, em cada camada e cabeça, se o peso de atenção do pronome vai mais pro
substantivo certo do que pro outro. Dois modelos de encoder (veem a frase
inteira) e um teste com o GPT-2 small (só vê o que veio antes), o modelo
que o Transformer Explainer usa. CPU, sem chave de API. Grava tudo em results/.
"""
import json
import re
import time
from pathlib import Path

import numpy as np
import torch
from transformers import AutoModel, AutoTokenizer

AQUI = Path(__file__).parent
RES = AQUI / "results"
MODELOS = {
    "DistilBERT multilíngue": "distilbert/distilbert-base-multilingual-cased",
    "XLM-RoBERTa base": "FacebookAI/xlm-roberta-base",
}
torch.manual_seed(0)


def ler(nome):
    with open(AQUI / "dados" / nome, encoding="utf-8") as fh:
        return [json.loads(l) for l in fh]


def span_palavra(texto, palavra, depois=0):
    m = re.search(r"\b" + re.escape(palavra) + r"\b", texto[depois:])
    if not m:
        raise ValueError(f"{palavra!r} não está em {texto!r}")
    return depois + m.start(), depois + m.end()


def tokens_do_span(offsets, ini, fim):
    return [i for i, (a, b) in enumerate(offsets) if b > a and a >= ini and b <= fim]


def atencao(tok, mod, frase):
    """Matriz [camadas, cabeças] com peso pro n1 e pro n2 a partir do pronome."""
    t = frase["texto"]
    enc = tok(t, return_offsets_mapping=True, return_tensors="pt")
    offsets = enc.pop("offset_mapping")[0].tolist()
    p_ini, p_fim = span_palavra(t, frase["pronome"], depois=t.index("porque"))
    pron = tokens_do_span(offsets, p_ini, p_fim)
    n1 = tokens_do_span(offsets, *span_palavra(t, frase["n1"]))
    n2 = tokens_do_span(offsets, *span_palavra(t, frase["n2"], depois=span_palavra(t, frase["n1"])[1]))
    assert pron and n1 and n2, (t, pron, n1, n2)
    with torch.no_grad():
        out = mod(**enc, output_attentions=True)
    att = torch.stack(out.attentions)[:, 0]  # [L, H, seq, seq]
    de = att[:, :, pron, :].mean(dim=2)  # média se o pronome virar mais de um token
    return de[:, :, n1].sum(-1).numpy(), de[:, :, n2].sum(-1).numpy()


def escolha(a1, a2):
    return np.where(a1 > a2, 1, 2)  # 1 = olhou mais pro 1º substantivo


def avalia(nome, repo, A, B):
    t0 = time.time()
    tok = AutoTokenizer.from_pretrained(repo)
    mod = AutoModel.from_pretrained(repo, attn_implementation="eager", use_safetensors=True).eval()
    carga = time.time() - t0
    escA = np.stack([escolha(*atencao(tok, mod, f)) for f in A])  # [n, L, H]
    attB = [atencao(tok, mod, f) for f in B]
    escB = np.stack([escolha(*x) for x in attB])
    certoA = np.array([f["certo"] for f in A])[:, None, None]
    certoB = np.array([f["certo"] for f in B])[:, None, None]
    accA = (escA == certoA).mean(0)
    accB = (escB == certoB).mean(0)
    L, H = accA.shape
    # pares gêmeos: frase a e b em sequência
    pa, pb = escB[0::2], escB[1::2]
    virou = (pa != pb).mean(0)  # fração dos pares em que a cabeça trocou de substantivo
    ambos = ((pa == certoB[0::2]) & (pb == certoB[1::2])).mean(0)  # acertou as duas do par
    sel = np.arange(len(B) // 2) < 10  # pares 0-9 escolhem, 10-19 testam
    accB_sel = ((escB == certoB)[np.repeat(sel, 2)]).mean(0)
    accB_tst = ((escB == certoB)[np.repeat(~sel, 2)]).mean(0)
    l, h = np.unravel_index(np.argmax(accB_sel), accB_sel.shape)
    lA, hA = np.unravel_index(np.argmax(accA), accA.shape)
    # peso médio do pronome nos dois substantivos, por camada (média das cabeças)
    pesoB1 = np.mean([x[0] for x in attB], axis=0)
    pesoB2 = np.mean([x[1] for x in attB], axis=0)
    r = {
        "modelo": nome, "repo": repo, "camadas": int(L), "cabecas_por_camada": int(H),
        "total_cabecas": int(L * H), "carga_s": round(carga, 1),
        "genero": {
            "melhor_cabeca": f"L{lA}H{hA}", "melhor_acerto": int(round(accA[lA, hA] * len(A))),
            "cabecas_com_20_de_20": int((accA == 1).sum()),
            "cabecas_com_18_ou_mais": int((accA * len(A) >= 18).sum()),
            "acerto_medio_cabecas": round(float(accA.mean()) * len(A), 1), "n": len(A),
        },
        "sentido": {
            "n": len(B), "pares": len(B) // 2,
            "melhor_cabeca_total": int(round(accB.max() * len(B))),
            "cabeca_escolhida_pares_0_9": f"L{l}H{h}",
            "acerto_escolha_20": int(round(accB_sel[l, h] * 20)),
            "acerto_teste_20": int(round(accB_tst[l, h] * 20)),
            "melhor_cabeca_no_teste_20": int(round(accB_tst.max() * 20)),
            "acerto_medio_cabecas": round(float(accB.mean()) * len(B), 1),
            "cabecas_com_30_ou_mais_de_40": int((accB * len(B) >= 30).sum()),
            "max_pares_que_viraram": int(round(virou.max() * 20)),
            "media_pares_que_viraram": round(float(virou.mean()) * 20, 1),
            "cabecas_que_nunca_viraram": int((virou == 0).sum()),
            "max_pares_com_as_duas_certas": int(round(ambos.max() * 20)),
            "cabecas_mesma_cabeca_genero": f"L{lA}H{hA}",
            "acerto_cabeca_genero_no_sentido_40": int(round(accB[lA, hA] * len(B))),
        },
        "acc_genero_por_cabeca": accA.round(3).tolist(),
        "acc_sentido_por_cabeca": accB.round(3).tolist(),
        "pares_virados_por_cabeca": virou.round(3).tolist(),
        "peso_medio_n1_por_camada": pesoB1.mean(1).round(4).tolist(),
        "peso_medio_n2_por_camada": pesoB2.mean(1).round(4).tolist(),
    }
    return r


def gpt2_teste():
    """A frase clássica do pronome, no GPT-2 small (o modelo do Transformer Explainer). Modelo causal: o token
    'it' só enxerga o que veio antes dele."""
    repo = "openai-community/gpt2"
    tok = AutoTokenizer.from_pretrained(repo)
    mod = AutoModel.from_pretrained(repo, attn_implementation="eager", use_safetensors=True).eval()

    def pesos(frase):
        ids = tok(frase, return_tensors="pt")
        toks = tok.convert_ids_to_tokens(ids["input_ids"][0])
        i_it = toks.index("Ġit")
        with torch.no_grad():
            att = torch.stack(mod(**ids, output_attentions=True).attentions)[:, 0]
        return toks, att[:, :, i_it, :].numpy()

    base = "The cat sat on the mat because it was tired."
    toks, a = pesos(base)
    ic, im = toks.index("Ġcat"), toks.index("Ġmat")
    _, a_dirty = pesos("The cat sat on the mat because it was dirty.")
    toks_d, a_dog = pesos("The dog sat on the mat because it was tired.")
    L, H = a.shape[:2]
    cat, mat = a[:, :, ic], a[:, :, im]
    l, h = np.unravel_index(np.argmax(cat), cat.shape)
    return {
        "repo": repo, "frase": base, "tokens": toks,
        "L5H3_indice_0": {"cat": round(float(cat[5, 3]), 3), "mat": round(float(mat[5, 3]), 3)},
        "L4H2_contando_de_1": {"cat": round(float(cat[4, 2]), 3), "mat": round(float(mat[4, 2]), 3)},
        "maior_peso_it_para_cat": {"cabeca": f"L{l}H{h}", "cat": round(float(cat[l, h]), 3),
                                    "mat": round(float(mat[l, h]), 3)},
        "cabecas_cat_maior_que_mat": int((cat > mat).sum()), "total_cabecas": int(L * H),
        "dog_L5H3": round(float(a_dog[5, 3, toks_d.index("Ġdog")]), 3),
        "tired_vs_dirty_maior_diferenca_no_it": float(np.abs(a - a_dirty).max()),
        "peso_no_primeiro_token_media": round(float(a[:, :, 0].mean()), 3),
    }


def main():
    RES.mkdir(exist_ok=True)
    A, B = ler("genero.jsonl"), ler("sentido.jsonl")
    resultados = [avalia(n, r, A, B) for n, r in MODELOS.items()]
    g = gpt2_teste()
    json.dump({"encoders": resultados, "gpt2": g}, open(RES / "resultado.json", "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    linhas = ["Demo 33 · atenção do pronome (ele/ela) em frases sintéticas de enfermagem", ""]
    linhas.append(f"Conjunto A (gênero decide): {len(A)} frases · Conjunto B (sentido decide): {len(B)} frases em 20 pares gêmeos")
    linhas.append("Acerto = o pronome deu mais peso de atenção ao substantivo certo do que ao outro. Chute fixo = 50%.")
    for r in resultados:
        ge, se = r["genero"], r["sentido"]
        linhas += ["", f"== {r['modelo']} ({r['repo']}): {r['camadas']} camadas x {r['cabecas_por_camada']} cabeças = {r['total_cabecas']}",
                   f"A gênero: melhor cabeça {ge['melhor_cabeca']} acertou {ge['melhor_acerto']}/20; cabeças com 20/20: {ge['cabecas_com_20_de_20']}; com 18+/20: {ge['cabecas_com_18_ou_mais']}; média das cabeças {ge['acerto_medio_cabecas']}/20",
                   f"B sentido: melhor cabeça {se['melhor_cabeca_total']}/40 (olhando as 40, otimista); média das cabeças {se['acerto_medio_cabecas']}/40; cabeças com 30+/40: {se['cabecas_com_30_ou_mais_de_40']}",
                   f"B escolha honesta: cabeça {se['cabeca_escolhida_pares_0_9']} escolhida nos pares 0-9 ({se['acerto_escolha_20']}/20) acertou {se['acerto_teste_20']}/20 nos pares 10-19",
                   f"B pares gêmeos: a cabeça que mais trocou de substantivo trocou em {se['max_pares_que_viraram']}/20 pares (média {se['media_pares_que_viraram']}); cabeças que nunca trocaram: {se['cabecas_que_nunca_viraram']}/{r['total_cabecas']}; máximo de pares com as duas frases certas: {se['max_pares_com_as_duas_certas']}/20",
                   f"A melhor cabeça de gênero ({se['cabecas_mesma_cabeca_genero']}) no conjunto B: {se['acerto_cabeca_genero_no_sentido_40']}/40",
                   f"carga do modelo: {r['carga_s']} s"]
    linhas += ["", "== GPT-2 small (o modelo do Transformer Explainer)", f"frase: {g['frase']}",
               f"it -> cat / mat em L5H3 (índice começando em 0): {g['L5H3_indice_0']['cat']} / {g['L5H3_indice_0']['mat']}",
               f"it -> cat / mat em L4H2 (contando de 1, a mesma 'camada 5 cabeça 3'): {g['L4H2_contando_de_1']['cat']} / {g['L4H2_contando_de_1']['mat']}",
               f"maior peso it -> cat: {g['maior_peso_it_para_cat']}",
               f"cabeças em que cat > mat: {g['cabecas_cat_maior_que_mat']}/{g['total_cabecas']}",
               f"trocando cat por dog, it -> dog em L5H3: {g['dog_L5H3']}",
               f"'tired' trocado por 'dirty': maior diferença nos pesos do token it = {g['tired_vs_dirty_maior_diferenca_no_it']:.6f}",
               f"peso médio do it no 1º token da frase ('The'): {g['peso_no_primeiro_token_media']}"]
    (RES / "saida.txt").write_text("\n".join(linhas) + "\n", encoding="utf-8")
    print("\n".join(linhas))
    grafico(resultados)


def grafico(resultados):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axs = plt.subplots(len(resultados), 2, figsize=(11, 3.4 * len(resultados)), squeeze=False)
    for i, r in enumerate(resultados):
        for j, (chave, tit, n) in enumerate((("acc_genero_por_cabeca", "A · gênero decide (20 frases)", 20),
                                             ("acc_sentido_por_cabeca", "B · sentido decide (40 frases)", 40))):
            m = np.array(r[chave]) * n
            ax = axs[i][j]
            im = ax.imshow(m, cmap="viridis", vmin=0, vmax=n, aspect="auto")
            ax.set_title(f"{r['modelo']} · {tit}", fontsize=10)
            ax.set_xlabel("cabeça"); ax.set_ylabel("camada")
            ax.set_xticks(range(m.shape[1])); ax.set_yticks(range(m.shape[0]))
            ax.tick_params(labelsize=7)
            fig.colorbar(im, ax=ax, label="acertos")
    fig.suptitle("Em quantas frases o pronome olhou mais pro substantivo certo, por cabeça de atenção", fontsize=11)
    fig.tight_layout()
    fig.savefig(RES / "cabecas.png", dpi=110)


if __name__ == "__main__":
    main()
