// Jeito 1: a tool é um proxy de FHIR. Devolve o recurso como está no servidor.
using System.ComponentModel;
using System.Text.Json.Nodes;
using ModelContextProtocol.Server;

[McpServerToolType]
public static class FhirCru
{
    static string Searchset(IEnumerable<JsonNode> recursos)
    {
        var entry = new JsonArray();
        foreach (var r in recursos)
            entry.Add(new JsonObject
            {
                ["fullUrl"] = $"urn:uuid:{r["id"]}",
                ["resource"] = r.DeepClone(),
                ["search"] = new JsonObject { ["mode"] = "match" },
            });
        return Dados.Texto(new JsonObject
        {
            ["resourceType"] = "Bundle", ["type"] = "searchset", ["total"] = entry.Count, ["entry"] = entry,
        });
    }

    [McpServerTool(Name = "fhir_ler_patient")]
    [Description("GET Patient/{id}. Devolve o recurso Patient FHIR R4 completo.")]
    public static string LerPatient([Description("id do Patient")] string id) =>
        Dados.Do("Patient").FirstOrDefault(p => (string?)p["id"] == id) is { } p
            ? Dados.Texto(p) : "{\"resourceType\":\"OperationOutcome\",\"issue\":[{\"severity\":\"error\",\"code\":\"not-found\"}]}";

    [McpServerTool(Name = "fhir_buscar_observation")]
    [Description("GET Observation?subject=Patient/{id}&code={loinc}. Devolve um Bundle searchset com as Observation completas.")]
    public static string BuscarObservation([Description("id do Patient")] string paciente,
                                           [Description("código LOINC, opcional")] string? codigo = null) =>
        Searchset(Dados.DoPaciente("Observation", paciente).Where(o => codigo is null || Dados.TemCodigo(o, codigo)));

    [McpServerTool(Name = "fhir_buscar_condition")]
    [Description("GET Condition?subject=Patient/{id}. Devolve um Bundle searchset com as Condition completas.")]
    public static string BuscarCondition([Description("id do Patient")] string paciente) =>
        Searchset(Dados.DoPaciente("Condition", paciente));
}
