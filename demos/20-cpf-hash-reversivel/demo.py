"""Demo 20: hash de CPF não é pseudonimização. Quanto tempo leva pra reverter?

Pseudonimiza 1.000 CPFs sintéticos de 4 jeitos e ataca cada um com o que um
atacante teria em mãos se copiasse a tabela pseudonimizada:

  M1 sha256(cpf)                        sem segredo
  M2 sha256(sal + cpf)                  sal fixo guardado junto da tabela
  M3 hmac_sha256(chave, cpf)            chave guardada em outro lugar
  M4 scrypt(cpf, sal, n=2**14)          hash lento, sal fixo junto da tabela

O ataque enumera CPFs válidos (9 dígitos de base + 2 verificadores calculados),
calcula o hash de cada um e confere se ele está na tabela. Só biblioteca padrão.

Uso:
  python demo.py                 # M1, M2 e M3 (chave vazada) na região fiscal 8: 10^8 candidatos
  python demo.py --completo      # também M1 no espaço inteiro: 10^9 candidatos
"""
import argparse
import hashlib
import hmac
import json
import os
import platform
import sys
import time
from multiprocessing import Pool
from pathlib import Path

from cpf_sintetico import gerar_cpfs

AQUI = Path(__file__).parent
RESULTS = AQUI / "results"
SAL_FIXO = b"nursia-demo-20-sal-fixo"          # fica no código/config, junto da tabela
SCRYPT = dict(n=2**14, r=8, p=1, dklen=32)


# ---------- pseudonimização ----------
def m1(cpf: bytes) -> bytes:
    return hashlib.sha256(cpf).digest()


def m2(cpf: bytes) -> bytes:
    return hashlib.sha256(SAL_FIXO + cpf).digest()


def m3(cpf: bytes, chave: bytes) -> bytes:
    return hmac.new(chave, cpf, hashlib.sha256).digest()


def m4(cpf: bytes) -> bytes:
    return hashlib.scrypt(cpf, salt=SAL_FIXO, **SCRYPT)


# ---------- ataque por enumeração ----------
# Pré-cálculo dos 4 últimos dígitos da base: somas parciais dos dois verificadores.
_W1 = [10, 9, 8, 7, 6, 5, 4, 3, 2]
_W2 = [11, 10, 9, 8, 7, 6, 5, 4, 3]
_BAIXO = []
for j in range(10_000):
    s = f"{j:04d}"
    _BAIXO.append((s.encode(),
                   sum(int(d) * w for d, w in zip(s, _W1[5:])),
                   sum(int(d) * w for d, w in zip(s, _W2[5:]))))
_DV = [[f"{a}{b}".encode() for b in range(10)] for a in range(10)]

_ALVOS: set = set()
_MODO = ""
_CHAVE = b""


def _init(alvos, modo, chave, baixo):
    global _ALVOS, _MODO, _CHAVE, _BAIXO
    _ALVOS, _MODO, _CHAVE, _BAIXO = alvos, modo, chave, baixo


def _fatia(altos: range) -> list[bytes]:
    """Enumera bases cujo prefixo de 5 dígitos está em `altos`. Devolve os CPFs achados."""
    achados = []
    alvos = _ALVOS
    if _MODO == "m1":
        def h(x): return hashlib.sha256(x).digest()
    elif _MODO == "m2":
        def h(x): return hashlib.sha256(SAL_FIXO + x).digest()
    else:
        chave = _CHAVE
        def h(x): return hmac.new(chave, x, hashlib.sha256).digest()
    for alto in altos:
        p = f"{alto:05d}"
        s1a = sum(int(d) * w for d, w in zip(p, _W1[:5]))
        s2a = sum(int(d) * w for d, w in zip(p, _W2[:5]))
        pb = p.encode()
        for bb, s1b, s2b in _BAIXO:
            d1 = ((s1a + s1b) * 10) % 11 % 10
            d2 = ((s2a + s2b + d1 * 2) * 10) % 11 % 10
            cpf = pb + bb + _DV[d1][d2]
            if h(cpf) in alvos:
                achados.append(cpf)
    return achados


def atacar(alvos: set, modo: str, chave: bytes, baixo: list, workers: int):
    """Enumera 10^5 prefixos x len(baixo) sufixos em `workers` processos."""
    altos = range(100_000)
    blocos = [range(a, a + 1) for a in altos]
    t0 = time.perf_counter()
    with Pool(workers, initializer=_init, initargs=(alvos, modo, chave, baixo)) as pool:
        achados = [c for parte in pool.imap_unordered(_fatia, blocos, chunksize=8) for c in parte]
    return achados, time.perf_counter() - t0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--completo", action="store_true", help="M1 no espaço inteiro (10^9)")
    ap.add_argument("--regiao", type=int, default=8, help="9º dígito do CPF (região fiscal)")
    ap.add_argument("--n", type=int, default=1000)
    ap.add_argument("--workers", type=int, default=os.cpu_count() or 1)
    a = ap.parse_args()

    cpfs = [c.encode() for c in gerar_cpfs(a.n)]
    na_regiao = sum(1 for c in cpfs if c[8:9] == str(a.regiao).encode())
    chave = os.urandom(32)            # M3: chave nunca gravada

    tabelas = {
        "m1": {m1(c) for c in cpfs},
        "m2": {m2(c) for c in cpfs},
        "m3": {m3(c, chave) for c in cpfs},
    }

    # Restringe o bloco baixo à região pedida (o 9º dígito é o último do bloco baixo).
    completo_baixo = _BAIXO
    regiao_b = str(a.regiao).encode()
    baixo_regiao = [t for t in completo_baixo if t[0][3:4] == regiao_b]

    res = {
        "data": time.strftime("%Y-%m-%d %H:%M %z"),
        "python": platform.python_version(),
        "plataforma": platform.platform(),
        "cpu": os.cpu_count(),
        "workers": a.workers,
        "cpfs_sinteticos": a.n,
        "regiao": a.regiao,
        "cpfs_na_regiao": na_regiao,
        "ataques": [],
    }

    def rodar(nome, modo, chave_atacante, baixo, rotulo):
        candidatos = 100_000 * len(baixo)
        achados, seg = atacar(tabelas[modo], modo, chave_atacante, baixo, a.workers)
        r = {
            "metodo": nome, "espaco": rotulo, "candidatos": candidatos,
            "revertidos": len(set(achados)), "segundos": round(seg, 1),
            "hashes_por_segundo": round(candidatos / seg),
        }
        res["ataques"].append(r)
        print(f"{nome:42s} {rotulo:10s} {candidatos:>13,d} candidatos  "
              f"{r['revertidos']:>5d} revertidos  {seg:8.1f} s  {r['hashes_por_segundo']:>11,d} h/s",
              flush=True)

    rot = f"regiao {a.regiao}"
    rodar("M1 sha256(cpf)", "m1", b"", baixo_regiao, rot)
    rodar("M2 sha256(sal fixo + cpf)", "m2", b"", baixo_regiao, rot)
    rodar("M3 hmac_sha256(chave, cpf), chave vazada", "m3", chave, baixo_regiao, rot)
    # M3 sem a chave: o atacante não tem o que calcular. Tenta com uma chave errada.
    rodar("M3 hmac_sha256(chave, cpf), chave errada", "m3", os.urandom(32), baixo_regiao, rot)
    if a.completo:
        rodar("M1 sha256(cpf)", "m1", b"", completo_baixo, "completo")

    # M4: custo por hash e estimativa (não enumerado).
    amostra = cpfs[:50]
    t0 = time.perf_counter()
    for c in amostra:
        m4(c)
    por_hash = (time.perf_counter() - t0) / len(amostra)
    res["scrypt"] = {
        "parametros": SCRYPT, "amostra": len(amostra),
        "ms_por_hash": round(por_hash * 1000, 2),
        "estimativa_horas_regiao_1_nucleo": round(por_hash * 1e8 / 3600, 1),
        "estimativa_dias_completo_1_nucleo": round(por_hash * 1e9 / 86400, 1),
        "obs": "estimativa = ms_por_hash x candidatos; não enumerado",
    }
    print(f"M4 scrypt(n=2**14): {por_hash*1000:.2f} ms por hash; "
          f"estimativa região: {res['scrypt']['estimativa_horas_regiao_1_nucleo']} h, "
          f"espaço inteiro: {res['scrypt']['estimativa_dias_completo_1_nucleo']} dias (1 núcleo)")

    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "resultado.json").write_text(json.dumps(res, indent=2, ensure_ascii=False) + "\n")
    print(f"\nCPFs sintéticos: {a.n} · na região {a.regiao}: {na_regiao} · "
          f"Python {res['python']} · {res['cpu']} CPUs · {a.workers} processos")
    return 0


if __name__ == "__main__":
    sys.exit(main())
