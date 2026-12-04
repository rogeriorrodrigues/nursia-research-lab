// Jeito 2: a tool responde a pergunta clínica e devolve só o necessário, sem nome nem documento.
using System.ComponentModel;
using System.Text.Json;
using ModelContextProtocol.Server;

[McpServerToolType]
public static class FhirEnxuto
{
    [McpServerTool(Name = "paciente_resumo")]
    [Description("Idade em anos completos (na data de referência do servidor) e sexo. Sem nome, documento ou contato.")]
    public static string PacienteResumo([Description("id do Patient")] string id)
    {
        var p = Dados.Do("Patient").FirstOrDefault(r => (string?)r["id"] == id);
        if (p is null) return "{\"erro\":\"paciente não encontrado\"}";
        var nasc = DateOnly.Parse((string)p["birthDate"]!);
        var idade = Dados.Hoje.Year - nasc.Year - (Dados.Hoje < nasc.AddYears(Dados.Hoje.Year - nasc.Year) ? 1 : 0);
        return JsonSerializer.Serialize(new { id, idade_anos = idade, sexo = (string?)p["gender"] }, Dados.Json);
    }

    [McpServerTool(Name = "ultimas_medidas")]
    [Description("As n medidas mais recentes de um código LOINC: data, valor e unidade, da mais nova pra mais velha.")]
    public static string UltimasMedidas([Description("id do Patient")] string paciente,
                                        [Description("código LOINC")] string loinc,
                                        [Description("quantas, de 1 a 10")] int n = 1)
    {
        var medidas = Dados.DoPaciente("Observation", paciente)
            .Where(o => Dados.TemCodigo(o, loinc))
            .OrderByDescending(o => (string?)o["effectiveDateTime"])
            .Take(Math.Clamp(n, 1, 10))
            .Select(o => new
            {
                data = (string?)o["effectiveDateTime"],
                valor = (double?)o["valueQuantity"]?["value"],
                unidade = (string?)o["valueQuantity"]?["unit"],
            });
        return JsonSerializer.Serialize(medidas, Dados.Json);
    }

    [McpServerTool(Name = "condicoes")]
    [Description("Condições do paciente: código SNOMED, nome e início. situacao = \"ativa\" (padrão) ou \"todas\".")]
    public static string Condicoes([Description("id do Patient")] string paciente,
                                   [Description("ativa ou todas")] string situacao = "ativa")
    {
        var lista = Dados.DoPaciente("Condition", paciente)
            .Select(c => new
            {
                snomed = (string?)c["code"]?["coding"]?[0]?["code"],
                nome = (string?)c["code"]?["text"],
                desde = (string?)c["onsetDateTime"],
                situacao = (string?)c["clinicalStatus"]?["coding"]?[0]?["code"] == "active" ? "ativa" : "resolvida",
            })
            .Where(c => situacao == "todas" || c.situacao == "ativa");
        return JsonSerializer.Serialize(lista, Dados.Json);
    }
}
