# 23 · Agent Framework .NET 1.29.0: o que fica no histórico quando o streaming é cancelado

A versão 1.29.0 do Microsoft Agent Framework para .NET (NuGet `Microsoft.Agents.AI`, MIT, publicada no NuGet em 07/12/2026) tem a opção experimental `PersistPartialMessagesOnCancellation`. Ela decide o que acontece com a conversa quando o usuário cancela uma resposta em streaming no meio. Esta demo mede isso com um `IChatClient` falso e determinístico, sem modelo e sem rede: a resposta completa tem 120 palavras e o chamador cancela na 40ª.

Resultado (09/12/2026, Linux, .NET 10.0.16): com a opção **desligada (padrão)**, o histórico fica com **0 mensagens**. Some a resposta parcial e some também a pergunta do usuário; no turno seguinte o modelo recebe 1 mensagem só. **Ligada**, o histórico guarda **2 mensagens** (a pergunta e as **40 palavras** recebidas), com a marca `agent_framework.partial_response_message`, e o modelo recebe 3 mensagens no turno seguinte. A opção da execução (`ChatClientAgentRunOptions`) vence a do agente nos dois sentidos. Sem efeito: `RunAsync` sem streaming e sair do laço sem cancelar o token (0 mensagens nos dois). Num cenário com chamada de tool, o chamador só recebeu a 40ª atualização depois que o cliente falso tinha gerado as 121; ele cancelou ali, e a tool rodou **depois** do pedido de cancelamento.

*English: Microsoft Agent Framework .NET 1.29.0 added the experimental `PersistPartialMessagesOnCancellation` option. With a deterministic fake `IChatClient` (no model, no network) streaming a 120-word answer and the caller cancelling at update 40: default (off) leaves 0 messages in the session history, so even the user's question is lost and the next turn sends 1 message to the model; on, the history keeps 2 messages (the question and the 40 words received), tagged with `agent_framework.partial_response_message`, and the next turn sends 3. The per-run option overrides the agent option both ways. No effect on non-streaming `RunAsync` or when the caller breaks out of the loop without cancelling the token. In a run with a tool call, the 40th update only reached the caller after the fake client had produced all 121, and the tool ran after cancellation was requested.*

Artigo: https://rogerio.eti.br/agent-framework-resposta-parcial-cancelamento/

No cenário E, o `FunctionInvokingChatClient` segura as atualizações da iteração em que aparece a chamada de tool (comentário em `InvocableFunctionBypassingChatClient.cs` na tag) e o laço da demo continua lendo depois do `Cancel()`, sem `break`: foi nessa leitura que a tool rodou.

## Como rodar (3 comandos)

Precisa do .NET SDK 10 (os pacotes 11.x que o `Microsoft.Agents.AI` 1.29.0 puxa não rodam no .NET 8: testei e deu `MissingMethodException` no `System.Text.Json`). Também usa `jq` no teste.

```bash
git clone https://github.com/rogeriorrodrigues/nursia-research-lab && cd nursia-research-lab/demos/23-maf-resposta-parcial
cd src && dotnet run -c Release && cd ..      # restaura o Microsoft.Agents.AI 1.29.0, roda os 7 cenários, grava results/
bash tests/verifica.sh                        # confere as afirmações centrais num diretório temporário
```

CPU, sem GPU, sem chave de API, sem conta, sem modelo. O resultado é determinístico: rodei duas vezes e o `resultado.json` saiu igual.

## Os 7 cenários

| cen | configuração | msgs no histórico | palavras guardadas | marca parcial | msgs que o modelo viu no turno 2 |
|---|---|---:|---:|---|---:|
| A | padrão (desligado), streaming, cancelado | 0 | 0 | não | 1 |
| B | ligado no agente, streaming, cancelado | 2 | 40 | sim | 3 |
| C | desligado no agente, ligado só nesta execução | 2 | 40 | sim | 3 |
| D | ligado no agente, desligado nesta execução | 0 | 0 | não | 1 |
| E | ligado, resposta com chamada de tool na 40ª atualização | 3 | 120 | sim | 4 |
| F | ligado, sem streaming (`RunAsync`), cancelado | 0 | 0 | não | 1 |
| G | ligado, chamador sai do laço sem cancelar o token | 0 | 0 | não | 1 |

No cenário E o chamador recebeu 122 atualizações e cancelou quando o cliente falso já tinha gerado 121. O histórico ficou com pergunta, resposta (120 palavras e a chamada) e o resultado da tool. A tool rodou depois do pedido de cancelamento.

## O que tem aqui

- `src/Program.cs`: o cliente falso (`ClienteFalso`), os 7 cenários e a gravação de `results/`. A opção é ligada assim:

```csharp
var opcoes = new ChatClientAgentOptions
{
    ChatOptions = new ChatOptions { Instructions = "..." },
    PersistPartialMessagesOnCancellation = true,   // padrão: false
};
var agente = new ChatClientAgent(cliente, opcoes);
// por execução: new ChatClientAgentRunOptions { PersistPartialMessagesOnCancellation = false }
```

- `tests/verifica.sh`: roda a demo num diretório temporário e confere 5 afirmações com `jq`.
- `gera_imagens.py`: gera `results/fluxo.png` (diagrama do artigo) e `results/capa.webp` a partir dos números de `saida.txt` (Pillow).
- `results/`: `saida.txt` (a tabela), `resultado.json` (tudo, com o começo do texto guardado), `versoes.txt`, `teste.txt`, `fluxo.png`, `capa.webp`.

## Limites

- Cliente falso, não modelo de verdade. Mede o que o framework guarda, não a qualidade da resposta retomada.
- Só o histórico gerenciado pelo framework (`InMemoryChatHistoryProvider`). A própria documentação diz que a opção não vale para histórico gerenciado pelo serviço, `ConversationId`, continuation tokens ou background responses.
- A API é experimental (aviso `MAAI001`) e pode mudar.
- O cenário E depende de como o `FunctionInvokingChatClient` (Microsoft.Extensions.AI 11.0.1) entrega as atualizações depois de uma chamada de tool. A ordem medida aqui vale para esse cliente falso; com um provedor real, confira antes de confiar no cancelamento pra parar uma tool com efeito colateral.

## Fonte

- Release: https://github.com/microsoft/agent-framework/releases/tag/dotnet-1.29.0 (tag no commit `05e5fe8`, 07/12/2026)
- Código da opção: `dotnet/src/Microsoft.Agents.AI/ChatClient/ChatClientAgentOptions.cs` e `ChatClientAgent.cs` na tag acima
- Pacote: https://www.nuget.org/packages/Microsoft.Agents.AI/1.29.0
