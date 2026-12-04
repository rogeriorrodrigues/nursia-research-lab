// Servidor MCP por HTTP em 127.0.0.1 com dois jeitos de expor o mesmo Bundle FHIR:
// FhirCru.cs devolve o recurso inteiro; FhirEnxuto.cs devolve só o campo que responde.
var builder = WebApplication.CreateBuilder(args);
builder.Logging.SetMinimumLevel(LogLevel.Warning);

builder.Services
    .AddMcpServer()
    .WithHttpTransport()
    .WithToolsFromAssembly();

var app = builder.Build();
app.MapMcp("/mcp");
app.Run(args.Length > 0 ? args[0] : "http://127.0.0.1:5091");
