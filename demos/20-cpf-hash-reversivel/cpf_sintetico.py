"""CPF sintético: válido pelo algoritmo dos dígitos verificadores, gerado ao acaso.

Os números são marcados como SINTÉTICOS. São gerados com semente fixa, ficam só
na memória e nunca são gravados em results/. Um CPF válido pelo algoritmo pode
coincidir com o de alguém real; por isso a demo não imprime nenhum.
"""
import random


def digitos_verificadores(base9: str) -> str:
    """Recebe os 9 primeiros dígitos e devolve os 2 verificadores."""
    s1 = sum(int(d) * p for d, p in zip(base9, range(10, 1, -1)))
    d1 = (s1 * 10) % 11 % 10
    s2 = sum(int(d) * p for d, p in zip(base9 + str(d1), range(11, 1, -1)))
    d2 = (s2 * 10) % 11 % 10
    return f"{d1}{d2}"


def cpf_valido(cpf: str) -> bool:
    return len(cpf) == 11 and cpf.isdigit() and cpf[9:] == digitos_verificadores(cpf[:9])


def gerar_cpfs(n: int = 1000, semente: int = 42) -> list[str]:
    """n CPFs distintos, 11 dígitos sem pontuação, espalhados pelas 10 regiões fiscais."""
    rnd = random.Random(semente)
    vistos: set[str] = set()
    while len(vistos) < n:
        base = f"{rnd.randrange(10**9):09d}"
        vistos.add(base + digitos_verificadores(base))
    return sorted(vistos)
