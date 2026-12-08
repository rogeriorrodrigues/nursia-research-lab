"""Prova a afirmacao central sem rede (so splitters de caractere)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from langchain_text_splitters import CharacterTextSplitter, RecursiveCharacterTextSplitter  # noqa: E402

import gera_notas  # noqa: E402
from demo import RE_CPF, mede, redige  # noqa: E402

NOTAS = gera_notas.gera()


def test_cpf_sintetico_e_invalido():
    for nota in NOTAS:
        cpf = nota["cpf"]
        assert cpf[10] != gera_notas.dv(cpf[:9] + cpf[9])


def test_redator_pega_os_dois_formatos():
    assert redige("CPF 123.456.789-09 e 12345678909.") == "CPF [CPF] e [CPF]."
    assert all(RE_CPF.search(n["texto"]) for n in NOTAS)


def test_redigir_depois_de_partir_vaza_e_antes_nao():
    fixo = CharacterTextSplitter(separator="", chunk_size=200, chunk_overlap=0)
    depois = mede(NOTAS, fixo, redigir_antes=False)
    antes = mede(NOTAS, fixo, redigir_antes=True)
    print(f"\ntamanho fixo 200: {depois['cpfs_cortados']} CPFs cortados, "
          f"{depois['cpfs_com_fragmento']} com fragmento depois do redator, "
          f"{depois['cpfs_remontaveis']} remontaveis; redigindo antes: {antes['cpfs_com_fragmento']}")
    assert depois["cpfs_com_fragmento"] > 0
    assert antes["cpfs_com_fragmento"] == 0


def test_recursivo_nao_corta_cpf_sem_espaco():
    rec = RecursiveCharacterTextSplitter(chunk_size=200, chunk_overlap=40)
    assert mede(NOTAS, rec, redigir_antes=False)["cpfs_com_fragmento"] == 0
