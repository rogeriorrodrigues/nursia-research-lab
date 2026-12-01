"""Prova a afirmação central num espaço pequeno (10^4 candidatos), em menos de 1 s."""
import hashlib
import hmac
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import demo  # noqa: E402
from cpf_sintetico import cpf_valido, digitos_verificadores, gerar_cpfs  # noqa: E402


def test_cpfs_sinteticos_validos_e_distintos():
    cpfs = gerar_cpfs(200)
    assert len(set(cpfs)) == 200 and all(cpf_valido(c) for c in cpfs)
    assert digitos_verificadores("111444777") == "35"   # exemplo didático clássico


def _alvos_com_prefixo(prefixo: int, n: int = 20):
    """n CPFs cujos 5 primeiros dígitos são `prefixo` (o ataque do teste só olha esse prefixo)."""
    cpfs = []
    for j in range(0, 10_000, 10_000 // n):
        base = f"{prefixo:05d}{j:04d}"
        cpfs.append((base + digitos_verificadores(base)).encode())
    return cpfs[:n]


def test_sha256_sem_segredo_reverte_tudo():
    cpfs = _alvos_com_prefixo(12345)
    demo._init({hashlib.sha256(c).digest() for c in cpfs}, "m1", b"", demo._BAIXO)
    achados = demo._fatia(range(12345, 12346))
    print(f"\nsha256(cpf): {len(set(achados))} de {len(cpfs)} revertidos em 10^4 candidatos")
    assert set(achados) == set(cpfs)


def test_hmac_com_chave_errada_nao_reverte():
    cpfs = _alvos_com_prefixo(12345)
    chave = os.urandom(32)
    alvos = {hmac.new(chave, c, hashlib.sha256).digest() for c in cpfs}
    demo._init(alvos, "m3", os.urandom(32), demo._BAIXO)
    assert demo._fatia(range(12345, 12346)) == []
    demo._init(alvos, "m3", chave, demo._BAIXO)
    achados = demo._fatia(range(12345, 12346))
    print(f"hmac com a chave errada: 0; com a chave vazada: {len(set(achados))} de {len(cpfs)}")
    assert set(achados) == set(cpfs)
