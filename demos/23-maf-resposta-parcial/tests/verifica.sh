#!/usr/bin/env bash
# Teste mínimo: roda a demo num diretório temporário e confere as 4 afirmações centrais.
set -euo pipefail
cd "$(dirname "$0")/../src"
tmp=$(mktemp -d)
dotnet run -c Release -- "$tmp" > /dev/null
j="$tmp/resultado.json"
check() { local nome="$1" expr="$2"; if [ "$(jq -r "$expr" "$j")" = "true" ]; then echo "ok   $nome"; else echo "FALHA $nome"; exit 1; fi; }
check "A: padrão não guarda nada"                 '.cenarios[0].msgs_historico == 0 and .cenarios[0].msgs_turno2 == 1'
check "B: ligado guarda pergunta + 40 palavras"    '.cenarios[1].msgs_historico == 2 and .cenarios[1].palavras_guardadas == 40 and .cenarios[1].marca_parcial'
check "C/D: a opção da execução vence a do agente" '.cenarios[2].msgs_historico == 2 and .cenarios[3].msgs_historico == 0'
check "F/G: sem streaming ou sem cancelar o token, nada" '.cenarios[5].msgs_historico == 0 and .cenarios[6].msgs_historico == 0'
check "E: a tool rodou depois do pedido de cancelamento" '.cenarios[4].tool == "depois do cancelamento"'
rm -rf "$tmp"
