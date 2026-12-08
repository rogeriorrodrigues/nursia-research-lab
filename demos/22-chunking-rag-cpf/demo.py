"""Chunking de RAG x CPF: o redator roda antes ou depois do splitter?

Para cada configuracao de splitter do langchain-text-splitters, mede em 500
notas sinteticas:
  - quantos CPFs o splitter cortou (nao ficaram inteiros em nenhum chunk);
  - redigindo DEPOIS de partir (regex em cada chunk): quantos CPFs deixaram
    fragmento de 3+ digitos na ponta de um chunk, e quantos podem ser
    remontados inteiros (11 digitos) juntando os fragmentos;
  - redigindo ANTES de partir: os mesmos numeros.
Grava results/saida.txt, results/resultado.json e results/versoes.txt.
"""
import json
import platform
import re
import sys
import time
from importlib.metadata import version
from pathlib import Path

from langchain_text_splitters import (CharacterTextSplitter,
                                      RecursiveCharacterTextSplitter,
                                      TokenTextSplitter)

AQUI = Path(__file__).parent
RESULTS = AQUI / "results"

# CPF formatado ou so digitos, sem digito colado antes ou depois.
RE_CPF = re.compile(r"(?<!\d)\d{3}\.?\d{3}\.?\d{3}-?\d{2}(?!\d)")
# Sequencia de digitos, aceitando . e - no meio (pega "230.97" e "2.151-44").
RE_DIGITOS = re.compile(r"\d(?:[\d.\-]*\d)?")
PONTA = " \n.-()"
# --ponta-simples refaz a 1a contagem (com bug): so espaco conta como "ponta".
if "--ponta-simples" in sys.argv:
    PONTA = None


def redige(texto):
    return RE_CPF.sub("[CPF]", texto)


def configuracoes():
    return [
        ("tamanho fixo 200 car., sem sobreposicao",
         CharacterTextSplitter(separator="", chunk_size=200, chunk_overlap=0)),
        ("tamanho fixo 200 car., sobreposicao 40",
         CharacterTextSplitter(separator="", chunk_size=200, chunk_overlap=40)),
        ("recursivo 200 car., sobreposicao 40",
         RecursiveCharacterTextSplitter(chunk_size=200, chunk_overlap=40)),
        ("recursivo 500 car., sobreposicao 50",
         RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)),
        ("token cl100k 64, sem sobreposicao",
         TokenTextSplitter(encoding_name="cl100k_base", chunk_size=64, chunk_overlap=0)),
        ("token cl100k 64, sobreposicao 16",
         TokenTextSplitter(encoding_name="cl100k_base", chunk_size=64, chunk_overlap=16)),
    ]


def fragmentos(chunk, cpf):
    """Posicoes do CPF (0..10) que sobram num chunk ja redigido.

    So conta sequencia de 3+ digitos que encosta na ponta do chunk e que e
    pedaco do CPF daquela nota: e o rastro de um CPF cortado ao meio.
    """
    cobertas = set()
    for m in RE_DIGITOS.finditer(chunk):
        dig = re.sub(r"\D", "", m.group())
        if len(dig) < 3:
            continue
        # "na ponta" ignora espaco e a pontuacao do CPF (". - ( )") em volta.
        na_ponta = (chunk[:m.start()].strip(PONTA) == ""
                    or chunk[m.end():].strip(PONTA) == "")
        if not na_ponta:
            continue
        pos = cpf.find(dig)
        while pos != -1:
            cobertas.update(range(pos, pos + len(dig)))
            pos = cpf.find(dig, pos + 1)
    return cobertas


def mede(notas, splitter, redigir_antes):
    cortados = vazou = remontavel = oito_mais = n_chunks = maior = 0
    exemplos = []
    for nota in notas:
        texto = nota["texto"]
        cpf = nota["cpf"]
        cpf_no_texto = RE_CPF.search(texto).group()
        if redigir_antes:
            chunks = splitter.split_text(redige(texto))
        else:
            bruto = splitter.split_text(texto)
            if not any(cpf_no_texto in c for c in bruto):
                cortados += 1
            chunks = [redige(c) for c in bruto]
        n_chunks += len(chunks)
        cobertas = set()
        maior_nota = 0
        for c in chunks:
            f = fragmentos(c, cpf)
            if f:
                cobertas |= f
                maior_nota = max(maior_nota, len(f))
        if cobertas:
            vazou += 1
            maior = max(maior, maior_nota)
            if len(cobertas) >= 8:
                oito_mais += 1
            if len(cobertas) == 11:
                remontavel += 1
            if not exemplos:
                exemplos.append({"nota": nota["id"], "digitos_que_sobram": len(cobertas),
                                 "chunks_com_pedaco": [c for c in chunks if fragmentos(c, cpf)]})
    return {"chunks": n_chunks, "cpfs_cortados": cortados if not redigir_antes else None,
            "cpfs_com_fragmento": vazou, "cpfs_8_ou_mais_digitos": oito_mais,
            "cpfs_remontaveis": remontavel,
            "maior_fragmento_digitos": maior, "exemplos": exemplos}


def main():
    notas = [json.loads(l) for l in (AQUI / "dados" / "notas.jsonl").open(encoding="utf-8")]
    RESULTS.mkdir(exist_ok=True)
    resultado = {"notas": len(notas), "configuracoes": []}
    linhas = [f"{len(notas)} notas sinteticas, 1 CPF por nota "
              f"({sum(n['formatado'] for n in notas)} formatados, "
              f"{sum(not n['formatado'] for n in notas)} so digitos)", ""]
    cab = (f"{'splitter':42} {'chunks':>6} {'cortados':>8} | {'depois: frag':>12} {'8+ dig':>6} "
           f"{'remonta':>7} | {'antes: frag':>11} {'remonta':>7}")
    linhas += [cab, "-" * len(cab)]
    t0 = time.perf_counter()
    for nome, splitter in configuracoes():
        depois = mede(notas, splitter, redigir_antes=False)
        antes = mede(notas, splitter, redigir_antes=True)
        resultado["configuracoes"].append({"splitter": nome, "redige_depois": depois, "redige_antes": antes})
        linhas.append(f"{nome:42} {depois['chunks']:>6} {depois['cpfs_cortados']:>8} | "
                      f"{depois['cpfs_com_fragmento']:>12} {depois['cpfs_8_ou_mais_digitos']:>6} "
                      f"{depois['cpfs_remontaveis']:>7} | "
                      f"{antes['cpfs_com_fragmento']:>11} {antes['cpfs_remontaveis']:>7}")
    seg = time.perf_counter() - t0
    resultado["segundos"] = round(seg, 2)
    linhas += ["", "cortados = CPF que nao ficou inteiro em nenhum chunk",
               "frag = CPF com pedaco de 3+ digitos sobrando na ponta de um chunk, depois do redator",
               "8+ dig = CPF com 8 ou mais dos 11 digitos sobrando (faltam 3 ou menos: no maximo 1.000 candidatos)",
               "remonta = CPF cujos 11 digitos aparecem somando os pedacos",
               f"tempo total: {seg:.2f} s"]
    for c in resultado["configuracoes"]:
        for ex in c["redige_depois"]["exemplos"][:1]:
            linhas += ["", f"exemplo ({c['splitter']}, {ex['nota']}, sobram {ex['digitos_que_sobram']} de 11 digitos):"]
            for ch in ex["chunks_com_pedaco"]:
                m = re.search(r"\d", ch)
                if ch[:m.start()].strip(PONTA) == "":
                    linhas.append(f"  chunk comeca: {ch[:70]!r}...")
                else:
                    linhas.append(f"  chunk termina: ...{ch[-70:]!r}")
    texto = "\n".join(linhas)
    print(texto)
    if PONTA is None:
        (RESULTS / "saida_ponta_simples.txt").write_text(texto + "\n", encoding="utf-8")
        return
    (RESULTS / "saida.txt").write_text(texto + "\n", encoding="utf-8")
    (RESULTS / "resultado.json").write_text(json.dumps(resultado, ensure_ascii=False, indent=2), encoding="utf-8")
    (RESULTS / "versoes.txt").write_text(
        f"python {platform.python_version()} ({platform.system()} {platform.machine()})\n"
        f"langchain-text-splitters {version('langchain-text-splitters')}\n"
        f"langchain-core {version('langchain-core')}\n"
        f"tiktoken {version('tiktoken')}\n", encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
