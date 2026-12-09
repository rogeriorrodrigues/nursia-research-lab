// Demo 23: o que o Microsoft Agent Framework .NET 1.29.0 guarda no histórico
// quando uma execução em streaming é cancelada, com PersistPartialMessagesOnCancellation
// desligado (padrão) e ligado. Sem modelo, sem rede: um IChatClient falso e determinístico
// manda a resposta palavra por palavra e o chamador cancela depois de N atualizações.
using System.Diagnostics;
using System.Runtime.CompilerServices;
using System.Text;
using System.Text.Json;
using Microsoft.Agents.AI;
using Microsoft.Extensions.AI;

const int TotalPalavras = 120;   // tamanho da resposta completa do cliente falso
const int CancelaEm = 40;        // o chamador cancela depois desta atualização

var cenarios = new List<Cenario>
{
    new("A", "padrão (desligado), streaming, cancelado", AgenteLiga: false, RunLiga: null, Modo.Streaming),
    new("B", "ligado no agente, streaming, cancelado", AgenteLiga: true, RunLiga: null, Modo.Streaming),
    new("C", "desligado no agente, ligado só nesta execução", AgenteLiga: false, RunLiga: true, Modo.Streaming),
    new("D", "ligado no agente, desligado nesta execução", AgenteLiga: true, RunLiga: false, Modo.Streaming),
    new("E", "ligado, resposta com chamada de tool na 40ª atualização", AgenteLiga: true, RunLiga: null, Modo.StreamingComTool),
    new("F", "ligado, sem streaming (RunAsync), cancelado", AgenteLiga: true, RunLiga: null, Modo.SemStreaming),
    new("G", "ligado, chamador sai do laço sem cancelar o token", AgenteLiga: true, RunLiga: null, Modo.SaiDoLaco),
};

var resultados = new List<Dictionary<string, object?>>();
foreach (var c in cenarios)
{
    resultados.Add(await Roda(c));
}

var versoes = new Dictionary<string, string>
{
    ["Microsoft.Agents.AI"] = typeof(ChatClientAgent).Assembly.GetName().Version!.ToString(),
    ["Microsoft.Agents.AI (informational)"] = InfoVersion(typeof(ChatClientAgent)),
    ["Microsoft.Extensions.AI.Abstractions (informational)"] = InfoVersion(typeof(IChatClient)),
    [".NET"] = Environment.Version.ToString(),
    ["OS"] = System.Runtime.InteropServices.RuntimeInformation.OSDescription,
};

var dir = args.Length > 0 ? args[0] : Path.Combine("..", "results");
Directory.CreateDirectory(dir);
var json = JsonSerializer.Serialize(new { versoes, total_palavras = TotalPalavras, cancela_em = CancelaEm, cenarios = resultados },
    new JsonSerializerOptions { WriteIndented = true, Encoder = System.Text.Encodings.Web.JavaScriptEncoder.UnsafeRelaxedJsonEscaping });
File.WriteAllText(Path.Combine(dir, "resultado.json"), json);

var sb = new StringBuilder();
sb.AppendLine($"Microsoft.Agents.AI {versoes["Microsoft.Agents.AI (informational)"]} · .NET {versoes[".NET"]}");
sb.AppendLine($"Resposta completa: {TotalPalavras} palavras. Cancelamento depois da atualização {CancelaEm}.");
sb.AppendLine();
sb.AppendLine("cen | configuração                                             | receb. | emitid. | exceção                    | msgs no histórico | palavras guardadas | marca parcial | tool call guardada | msgs que o modelo viu no turno 2 | tool");
foreach (var r in resultados)
{
    sb.AppendLine($"{r["cenario"],-3} | {r["descricao"],-56} | {r["atualizacoes_recebidas"],6} | {r["emitidas_pelo_cliente_quando_cancelou"],7} | {r["excecao"],-26} | {r["msgs_historico"],17} | {r["palavras_guardadas"],18} | {r["marca_parcial"],13} | {r["function_call_guardada"],18} | {r["msgs_turno2"],32} | {r["tool"]}");
}
File.WriteAllText(Path.Combine(dir, "saida.txt"), sb.ToString());
Console.Write(sb.ToString());

static string InfoVersion(Type t) =>
    t.Assembly.GetCustomAttributes(typeof(System.Reflection.AssemblyInformationalVersionAttribute), false)
        .OfType<System.Reflection.AssemblyInformationalVersionAttribute>().FirstOrDefault()?.InformationalVersion.Split('+')[0] ?? "?";

static async Task<Dictionary<string, object?>> Roda(Cenario c)
{
    var cliente = new ClienteFalso(TotalPalavras, comTool: c.Modo == Modo.StreamingComTool);
    using var cts = new CancellationTokenSource();
    string toolRodou = "não rodou";
    var opcoes = new ChatClientAgentOptions
    {
        Name = "plantao",
        ChatOptions = new ChatOptions
        {
            Instructions = "Explique campos de recursos FHIR em português simples.",
            Tools = [AIFunctionFactory.Create((string codigo) => { toolRodou = cts.IsCancellationRequested ? "depois do cancelamento" : "antes do cancelamento"; return $"sem dados para {codigo}"; }, "buscar_observacoes", "Busca Observation por código LOINC (sintético).")],
        },
        PersistPartialMessagesOnCancellation = c.AgenteLiga,
    };
    var agente = new ChatClientAgent(cliente, opcoes);
    var sessao = await agente.CreateSessionAsync();
    var runOpts = new ChatClientAgentRunOptions { PersistPartialMessagesOnCancellation = c.RunLiga };
    const string pergunta = "O que significa cada campo de uma Observation de pressão arterial?";

    string excecao = "nenhuma";
    int atualizacoes = 0;
    int emitidasNoCancelamento = -1;
    try
    {
        if (c.Modo == Modo.SemStreaming)
        {
            cts.CancelAfter(TimeSpan.FromMilliseconds(100));
            await agente.RunAsync(pergunta, sessao, runOpts, cts.Token);
        }
        else
        {
            await foreach (var _ in agente.RunStreamingAsync(pergunta, sessao, runOpts, cts.Token))
            {
                atualizacoes++;
                if (atualizacoes == CancelaEm)
                {
                    if (c.Modo == Modo.SaiDoLaco) break;   // descarta o stream sem cancelar o token
                    emitidasNoCancelamento = cliente.Emitidas;
                    cts.Cancel();
                }
            }
        }
    }
    catch (OperationCanceledException ex)
    {
        excecao = ex.GetType().Name;
    }

    // cópia: GetMessages devolve a lista viva, que o turno 2 vai mudar
    var historico = ((InMemoryChatHistoryProvider)agente.ChatHistoryProvider!).GetMessages(sessao).ToList();
    var assistente = historico.Where(m => m.Role == ChatRole.Assistant).ToList();
    var textoGuardado = string.Join(" ", assistente.Select(m => m.Text));
    int chamadasTurno1 = cliente.Chamadas;
    int palavrasGuardadas = textoGuardado.Split(' ', StringSplitOptions.RemoveEmptyEntries).Length;
    bool marca = assistente.Any(m => m.AdditionalProperties?.ContainsKey(ChatClientAgent.PartialResponseMessageMarkerKey) == true);
    bool functionCall = historico.SelectMany(m => m.Contents).OfType<FunctionCallContent>().Any();

    // Turno 2: uma pergunta nova, sem cancelar. O cliente falso registra quantas mensagens recebeu.
    cliente.Reinicia(curta: true);
    await foreach (var _ in agente.RunStreamingAsync("Continue de onde parou.", sessao, new ChatClientAgentRunOptions())) { }
    int msgsTurno2 = cliente.UltimaEntrada.Count;
    bool modeloViuParcial = cliente.UltimaEntrada.Any(m => m.Role == ChatRole.Assistant);

    return new Dictionary<string, object?>
    {
        ["cenario"] = c.Id,
        ["descricao"] = c.Descricao,
        ["agente_persist"] = c.AgenteLiga,
        ["run_persist"] = c.RunLiga,
        ["modo"] = c.Modo.ToString(),
        ["atualizacoes_recebidas"] = atualizacoes,
        ["emitidas_pelo_cliente_quando_cancelou"] = emitidasNoCancelamento,
        ["chamadas_ao_cliente_turno1"] = chamadasTurno1,
        ["tool"] = toolRodou,
        ["excecao"] = excecao,
        ["msgs_historico"] = historico.Count,
        ["papeis_historico"] = historico.Select(m => m.Role.Value).ToArray(),
        ["palavras_guardadas"] = palavrasGuardadas,
        ["marca_parcial"] = marca,
        ["function_call_guardada"] = functionCall,
        ["msgs_turno2"] = msgsTurno2,
        ["modelo_viu_resposta_parcial_no_turno2"] = modeloViuParcial,
        ["inicio_texto_guardado"] = textoGuardado.Length > 80 ? textoGuardado[..80] + "..." : textoGuardado,
    };
}

enum Modo { Streaming, StreamingComTool, SemStreaming, SaiDoLaco }

record Cenario(string Id, string Descricao, bool AgenteLiga, bool? RunLiga, Modo Modo);

/// <summary>IChatClient falso: devolve uma explicação sintética palavra por palavra.</summary>
sealed class ClienteFalso(int totalPalavras, bool comTool) : IChatClient
{
    private bool _curta;
    public List<ChatMessage> UltimaEntrada { get; private set; } = [];
    public int Emitidas { get; private set; }   // atualizações que o cliente já tinha gerado
    public int Chamadas { get; private set; }   // quantas vezes o agente chamou o cliente

    public void Reinicia(bool curta) => _curta = curta;

    private IEnumerable<string> Palavras()
    {
        if (_curta) { yield return "Retomando"; yield return "a"; yield return "explicação."; yield break; }
        string[] base_ = ("O campo status diz se a medida é final ou preliminar. O code traz o LOINC 85354-9 do painel de pressão " +
                          "arterial. O subject aponta pro Patient. O effectiveDateTime é a hora da medida. Cada component guarda " +
                          "um valor: sistólica com LOINC 8480-6 e diastólica com 8462-4, os dois em mm[Hg] no valueQuantity.").Split(' ');
        for (int i = 0; i < totalPalavras; i++) yield return base_[i % base_.Length];
    }

    public Task<ChatResponse> GetResponseAsync(IEnumerable<ChatMessage> messages, ChatOptions? options = null, CancellationToken cancellationToken = default)
    {
        UltimaEntrada = messages.ToList();
        return Lento(cancellationToken);

        async Task<ChatResponse> Lento(CancellationToken ct)
        {
            await Task.Delay(Timeout.Infinite, ct);   // nunca termina sozinho: só sai cancelado
            return new ChatResponse(new ChatMessage(ChatRole.Assistant, "nunca chega aqui"));
        }
    }

    public async IAsyncEnumerable<ChatResponseUpdate> GetStreamingResponseAsync(IEnumerable<ChatMessage> messages, ChatOptions? options = null,
        [EnumeratorCancellation] CancellationToken cancellationToken = default)
    {
        UltimaEntrada = messages.ToList();
        Chamadas++;
        int i = 0;
        foreach (var p in Palavras())
        {
            await Task.Yield();
            cancellationToken.ThrowIfCancellationRequested();
            i++;
            Emitidas++;
            yield return new ChatResponseUpdate(ChatRole.Assistant, (i == 1 ? "" : " ") + p) { MessageId = "m1" };
            if (comTool && !_curta && i == 39)
            {
                // a 40ª atualização é uma chamada de tool; o chamador cancela logo depois dela
                await Task.Yield();
                Emitidas++;
                yield return new ChatResponseUpdate(ChatRole.Assistant, [new FunctionCallContent("call_1", "buscar_observacoes",
                    new Dictionary<string, object?> { ["codigo"] = "8480-6" })]) { MessageId = "m1" };
            }
        }
    }

    public object? GetService(Type serviceType, object? serviceKey = null) => null;
    public void Dispose() { }
}
