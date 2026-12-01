# 20 · Hash de CPF não é pseudonimização: quanto tempo leva pra reverter

Muita base que vai pra treino de modelo, pra painel ou pra parceiro troca o CPF por um `sha256(cpf)` e chama isso de pseudonimização. O CPF tem 9 dígitos de base e 2 verificadores calculados, então só existem 10⁹ CPFs válidos. Esta demo pseudonimiza 1.000 CPFs sintéticos de quatro jeitos e ataca cada um com o que um atacante teria em mãos se copiasse a tabela: enumera os CPFs válidos, calcula o hash e confere.

Resultado (30/11/2026 à noite, horário de Brasília; Linux, 4 núcleos, Python 3.11.18, só biblioteca padrão): com `sha256(cpf)` puro, os **10⁹ candidatos** foram testados em **147,0 s** e **1.000 de 1.000** CPFs voltaram. Sal fixo guardado junto da tabela não mudou nada (105 de 105 na região fiscal 8, mesmo tempo). Com **HMAC-SHA256 e a chave fora da tabela**, o ataque com uma chave errada reverteu **0**; com a chave vazada, **105 de 105**. O `scrypt` (n=2¹⁴) custou **37,17 ms por hash**: pela conta, uns **430 dias** de um núcleo pro espaço inteiro (estimativa, não enumerado).

*English: Brazil's CPF tax ID has only 10^9 valid values (9 base digits plus 2 computed check digits). On a 4-core Linux machine, plain `sha256(cpf)` over 1,000 synthetic CPFs was fully reversed (1,000/1,000) by enumerating all 10^9 candidates in 147.0 s with Python's standard library. A fixed salt stored with the table changed nothing. HMAC-SHA256 with the key kept elsewhere: 0 reversed with a wrong key, all reversed with the leaked key. scrypt (n=2^14) cost 37.17 ms per hash, about 430 single-core days for the full space (estimate, not enumerated).*

Artigo: https://rogerio.eti.br/hash-cpf-pseudonimizacao-lgpd/

## Como rodar (3 comandos)

```bash
pip install -r requirements.txt          # só o pytest; a demo usa a biblioteca padrão
python demo.py --completo                # região fiscal 8 (10^8) nos 3 métodos + SHA-256 no espaço inteiro (10^9)
python -m pytest tests -q -s             # prova a afirmação central em 10^4 candidatos, em menos de 1 s
```

CPU, sem GPU, sem rede, sem chave de API, sem conta. Sem `--completo`, roda só a região 8 (uns 2 min com 4 núcleos). Use `--workers N` pra mudar o número de processos.

## O que mostra

| Método | O que fica com a tabela | Atacante precisa de |
|---|---|---|
| M1 `sha256(cpf)` | nada | só a tabela |
| M2 `sha256(sal + cpf)`, sal fixo | o sal, no mesmo código ou config | só a tabela e o código |
| M3 `hmac_sha256(chave, cpf)` | nada; a chave fica em outro lugar | a chave |
| M4 `scrypt(cpf, sal, n=2**14)` | o sal | só a tabela, e muito tempo |

- `cpf_sintetico.py`: gera CPFs válidos pelo algoritmo, com semente fixa. Ficam só na memória; nenhum é gravado em `results/`.
- `demo.py`: pseudonimiza, ataca por enumeração em processos paralelos e grava `results/`. O laço pré-calcula as somas dos dígitos verificadores dos 4 últimos dígitos da base pra não recalcular tudo a cada candidato.
- `tests/test_hash_cpf.py`: em 10⁴ candidatos, o `sha256(cpf)` volta inteiro, e o HMAC com chave errada volta 0.

O miolo do ataque:

```python
for bb, s1b, s2b in _BAIXO:                       # 4 últimos dígitos da base, pré-calculados
    d1 = ((s1a + s1b) * 10) % 11 % 10
    d2 = ((s2a + s2b + d1 * 2) * 10) % 11 % 10
    cpf = pb + bb + _DV[d1][d2]
    if hashlib.sha256(cpf).digest() in alvos:
        achados.append(cpf)
```

## Resultado real

Saída completa em [`results/resultado.txt`](results/resultado.txt) e [`results/resultado.json`](results/resultado.json); o teste em [`results/pytest.txt`](results/pytest.txt). 1.000 CPFs sintéticos, 105 deles na região fiscal 8 (o 9º dígito).

| Método | Espaço | Candidatos | Revertidos | Tempo | Hashes/s |
|---|---|---|---|---|---|
| M1 `sha256(cpf)` | região 8 | 100.000.000 | 105 de 105 | 18,9 s | 5.291.470 |
| M2 `sha256(sal fixo + cpf)` | região 8 | 100.000.000 | 105 de 105 | 19,0 s | 5.267.467 |
| M3 HMAC, chave vazada | região 8 | 100.000.000 | 105 de 105 | 48,4 s | 2.064.480 |
| M3 HMAC, chave errada | região 8 | 100.000.000 | 0 | 46,6 s | 2.145.355 |
| M1 `sha256(cpf)` | completo | 1.000.000.000 | 1.000 de 1.000 | 147,0 s | 6.800.716 |

| M4 `scrypt` (n=16384, r=8, p=1) | valor |
|---|---|
| custo medido (média de 50 hashes) | 37,17 ms por hash |
| estimativa, região 8, 1 núcleo | 1.032,4 h |
| estimativa, espaço inteiro, 1 núcleo | 430,2 dias |

## Limites honestos

- **Python puro, CPU, 4 processos.** É o piso, não o teto. Ferramenta de quebra de hash em GPU faz muito mais hashes por segundo. Se o meu Python reverteu tudo em 2 min e meio, um atacante com GPU não demora mais.
- **O scrypt não foi enumerado.** Os 430 dias são conta: custo médio por hash vezes 10⁹. Com muitos núcleos o tempo cai na mesma proporção. Hash lento compra tempo; não transforma CPF em dado anonimizado.
- **HMAC só vale o que a guarda da chave vale.** Com a chave vazada, a tabela volta igual ao SHA-256 puro. A demo gera a chave com `os.urandom` e não grava.
- **Formato do CPF.** A demo usa 11 dígitos sem pontuação. Se a base usa o formato com pontuação (`XXX.XXX.XXX-XX`), o atacante testa os dois formatos e dobra o custo. Só isso.
- **Não é parecer jurídico.** A LGPD define pseudonimização (art. 13, §4º) e dado anonimizado (art. 5º, III, e art. 12). A demo mede o esforço técnico; o enquadramento é com o seu jurídico e o seu encarregado.
- **Dado sintético.** CPFs válidos pelo algoritmo e sorteados com semente fixa. Um número válido pode coincidir com o de alguém real; por isso nenhum é impresso nem gravado.

## Fonte

- Python 3.11, módulos `hashlib` e `hmac` da biblioteca padrão (PSF License). Documentação: `Doc/library/hashlib.rst` e `Doc/library/hmac.rst` no repositório do CPython.
- Lei 13.709/2018 (LGPD), art. 5º, III e XI; art. 12; art. 13, §4º. O site do Planalto não abriu nesta sessão; o texto foi lido numa cópia pública em Markdown no GitHub, em 30/11/2026.

## Licença e crédito

MIT, como o resto do repositório. Parte do nursia-research-lab (NursIA, PPGINFOS/UFSC, bolsa FAPESC). Dado 100% sintético.

Como citar: Rodrigues, R. (2026). *Hash de CPF não é pseudonimização* (demo 20). nursia-research-lab. https://github.com/rogeriorrodrigues/nursia-research-lab/tree/main/demos/20-cpf-hash-reversivel
