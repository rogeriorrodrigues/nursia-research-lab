// Carrega o Bundle sintético uma vez. Data de referência fixa pra idade bater entre execuções.
using System.Text.Encodings.Web;
using System.Text.Json;
using System.Text.Json.Nodes;

public static class Dados
{
    public static readonly DateOnly Hoje = new(2026, 12, 1);
    public static readonly JsonSerializerOptions Json = new() { Encoder = JavaScriptEncoder.UnsafeRelaxedJsonEscaping };
    static readonly List<JsonNode> Todos;

    static Dados()
    {
        var caminho = Environment.GetEnvironmentVariable("BUNDLE_FHIR") ?? "dados/bundle.json";
        Todos = JsonNode.Parse(File.ReadAllText(caminho))!["entry"]!.AsArray()
            .Select(e => e!["resource"]!).ToList();
    }

    public static IEnumerable<JsonNode> Do(string tipo) =>
        Todos.Where(r => (string?)r["resourceType"] == tipo);

    public static IEnumerable<JsonNode> DoPaciente(string tipo, string id) =>
        Do(tipo).Where(r => (string?)r["subject"]?["reference"] == $"Patient/{id}");

    public static bool TemCodigo(JsonNode r, string codigo) =>
        r["code"]?["coding"]?.AsArray().Any(c => (string?)c?["code"] == codigo) == true;

    public static string Texto(JsonNode n) => n.ToJsonString(Json);
}
