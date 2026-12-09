# 24 · Docling 2.157.0: o rótulo certo de cada campo de formulário PDF

Formulário PDF preenchível (AcroForm) guarda o valor de cada campo, mas o nome técnico do campo quase nunca diz o que ele é (`Text12`, `campo_3`). Quem extrai precisa ligar o valor ao rótulo impresso ao lado. A versão 2.157.0 do Docling (MIT, 08/12/2026) passou a fazer isso, por padrão, com um classificador pequeno (`form_field_keying="classifier"`) no lugar da regra geométrica (`"geometric"`). Esta demo compara os dois modos numa ficha de admissão de enfermagem **sintética** com 28 campos, em 9 layouts de rótulo.

Resultado (09/12/2026, Linux, CPU, OCR desligado): o **classifier** acertou o rótulo de **27 de 28** campos; o **geometric**, **22 de 28**, e deixou 3 campos sem chave. A diferença está em 3 layouts: legenda abaixo do campo (0/2 contra 2/2), rótulo com pontilhado até o campo (o geometric devolve `Convênio ........`) e rótulo colado no campo vizinho (2/3 contra 3/3). Numa grade de 3 turnos, os dois erram o terceiro. Tempo por conversão da página: cerca de 0,9 a 1 s nos dois modos, sem diferença acima do ruído entre rodadas.

*English: Docling 2.157.0 keys AcroForm widgets to their printed labels with a small tree classifier by default (`form_field_keying="classifier"`) instead of the geometric rule. On a synthetic nursing admission form with 28 fields in 9 label layouts (CPU, OCR off), the classifier got the right label for 27/28 fields and geometric for 22/28, with 3 fields left without a key. The gap is in labels below the field (0/2 vs 2/2), dot leaders (geometric keeps the dots in the key) and labels packed next to a neighbouring field (2/3 vs 3/3). Both miss the third column of a 3-shift grid. Page conversion took about 0.9 to 1 s in both modes.*

Artigo: https://rogerio.eti.br/docling-formulario-pdf-rotulo-campo/

## Como rodar (3 comandos)

Python 3.11+. O `torch` em CPU vem do índice do PyTorch.

```bash
git clone https://github.com/rogeriorrodrigues/nursia-research-lab && cd nursia-research-lab/demos/24-docling-formulario-campos
pip install -r requirements.txt --extra-index-url https://download.pytorch.org/whl/cpu
python gera_formulario.py dados && python demo.py && python -m pytest tests -q
```

CPU, sem GPU, sem chave de API, sem conta. Na primeira execução o Docling baixa do Hugging Face os modelos de layout e o classificador (`docling-project/docling-form-field-classifier`, `model.npz` de 599.283 bytes, revisão fixada no código). O cache ficou com 506 MB.

## O que deu

| modo | rótulo certo | certo ignorando pontilhado | sem chave | mediana por conversão |
|---|---:|---:|---:|---:|
| geometric | 22/28 | 24/28 | 3 | 931,5 ms |
| classifier | 27/28 | 27/28 | 0 | 914,0 ms |

Por layout (geometric / classifier): esquerda 6/6 e 6/6 · acima 3/3 e 3/3 · duas linhas 3/3 e 3/3 · colado 2/3 e 3/3 · checkbox 4/4 e 4/4 · legenda abaixo 0/2 e 2/2 · direita 2/2 e 2/2 · pontilhado 0/2 e 2/2 · grade 2/3 e 2/3.

Na grade (linha "Temperatura (°C)", colunas Manhã, Tarde, Noite), o geometric usa o turno como chave e a linha como dica nos dois primeiros; o classifier usa a linha como chave e perde o turno. No terceiro, os dois devolvem "Noite" sem dica. Contei a grade como certa quando a chave ou a dica trazia o rótulo da linha.

Os acertos foram iguais em duas rodadas. Os tempos mudam entre rodadas (primeira: 1.052,1 e 1.010,4 ms; `results/tempos_rodada1.txt`).

## O que tem aqui

- `gera_formulario.py`: gera `dados/ficha_admissao_sintetica.pdf` (reportlab, 28 campos, todos os valores inventados) e `dados/gabarito.json` (rótulo esperado e retângulo de cada campo).
- `demo.py`: converte nos dois modos (1 aquecimento + 5 conversões cronometradas), liga cada item ao campo do gabarito pela posição do valor e compara a chave.
- `gera_imagens.py`: `results/por_layout.png` e `results/capa.webp`.
- `tests/test_formulario.py`: gabarito, normalização e o resultado gravado.
- `results/`: `saida.txt`, `resultado.json` (chave e dica de cada campo nos dois modos), `versoes.txt`, `pytest.txt`, `tempos_rodada1.txt`, imagens.

A opção:

```python
opts = PdfPipelineOptions(do_ocr=False, extract_form_fields=True, form_field_keying="classifier")
conv = DocumentConverter(format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=opts)})
```

## Limites

- Uma página, um formulário, feito por mim. O PR do Docling mediu 1.912 campos de 100 páginas do CommonForms (58,8% para 85,7%); aqui são 28 campos e o número não generaliza.
- Só AcroForm nativo. Formulário escaneado ou "achatado" (sem widgets) não passa por esse caminho.
- Comparação exata do texto (sem caixa, sem `:` final). O pontilhado conta como erro na coluna principal.
- Tempo é da conversão inteira da página, não só da etapa de formulário.

## Fonte

- Release: https://github.com/docling-project/docling/releases/tag/v2.157.0
- PR com o benchmark: https://github.com/docling-project/docling/pull/5712
- Opções: `docling/datamodel/pipeline_options.py` (`extract_form_fields`, `form_field_keying`) no pacote 2.157.0
- Pacote: https://pypi.org/project/docling/2.157.0/
