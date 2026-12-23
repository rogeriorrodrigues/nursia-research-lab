"""Tool MCP com saída estruturada: o que o cliente recebe em structured_content e em content.

Roda o servidor MCPServer do SDK Python do MCP em processo (sem rede, sem modelo).
Duas formas de escrever a mesma tool, com a mesma anotação de retorno:
  - devolve_dict:   a função devolve o dict que veio do monitor;
  - devolve_modelo: a função valida com SinaisVitais.model_validate e devolve o objeto.
Para cada leitura sintética, grava: deu erro? structured_content == texto de content?
o campo extra chegou ao texto?
"""
import asyncio
import json
import logging
from collections import Counter, defaultdict
from importlib.metadata import version
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field

from mcp import Client
from mcp.server.mcpserver import MCPServer

logging.disable(logging.CRITICAL)  # o SDK loga o traceback de cada erro; aqui só interessa o resultado

AQUI = Path(__file__).parent
TOOLS = ("devolve_dict", "devolve_modelo", "devolve_dict_sem_extra")
EXTRAS = ("nome_paciente", "obs_livre")


class SinaisVitais(BaseModel):
    leito: str
    fc: int = Field(ge=20, le=250, description="frequência cardíaca, bpm")
    spo2: int = Field(ge=50, le=100, description="saturação de O2, %")
    temp: float = Field(ge=30, le=45, description="temperatura axilar, °C")


class SinaisVitaisSemExtra(SinaisVitais):
    model_config = ConfigDict(extra="forbid")


servidor = MCPServer("sinais-vitais-sintetico")
atual: dict = {}


@servidor.tool()
def devolve_dict(leito: str) -> SinaisVitais:
    """Última leitura do monitor (sintético)."""
    return atual["leitura"]


@servidor.tool()
def devolve_modelo(leito: str) -> SinaisVitais:
    """Última leitura do monitor (sintético), validada antes de sair."""
    return SinaisVitais.model_validate(atual["leitura"])


@servidor.tool()
def devolve_dict_sem_extra(leito: str) -> SinaisVitaisSemExtra:
    """Mesma tool que devolve_dict, com o modelo recusando campo fora do schema."""
    return atual["leitura"]


def texto_do_content(res) -> str:
    return "".join(getattr(b, "text", "") for b in (res.content or []))


async def roda(leituras):
    linhas = []
    async with Client(servidor) as cliente:  # validate_tool_results=True é o padrão
        for item in leituras:
            atual["leitura"] = item["leitura"]
            for tool in TOOLS:
                res = await cliente.call_tool(tool, {"leito": item["leitura"]["leito"]})
                txt = texto_do_content(res)
                linha = {"tipo": item["tipo"], "tool": tool, "erro": bool(res.is_error), "texto": txt}
                if not res.is_error:
                    linha["estruturado"] = res.structured_content
                    linha["texto_igual_estruturado"] = json.loads(txt) == res.structured_content
                    linha["extra_no_texto"] = any(k in txt for k in EXTRAS)
                    linha["extra_no_estruturado"] = any(k in res.structured_content for k in EXTRAS)
                linhas.append(linha)
    return linhas


def resume(linhas):
    tab = defaultdict(Counter)
    for l in linhas:
        c = tab[(l["tipo"], l["tool"])]
        c["n"] += 1
        if l["erro"]:
            c["erro"] += 1
        else:
            c["ok"] += 1
            c["divergente"] += not l["texto_igual_estruturado"]
            c["extra_no_texto"] += l["extra_no_texto"]
            c["extra_no_estruturado"] += l["extra_no_estruturado"]
    return tab


def main():
    leituras = [json.loads(x) for x in (AQUI / "dados" / "leituras.jsonl").read_text(encoding="utf-8").splitlines()]
    linhas = asyncio.run(roda(leituras))
    tab = resume(linhas)
    tipos = list(dict.fromkeys(i["tipo"] for i in leituras))

    out = []
    out.append(f"mcp {version('mcp')} · pydantic {version('pydantic')} · {len(leituras)} leituras sintéticas")
    out.append("")
    out.append(f"{'tipo':22} | {'devolve_dict':^30} | {'devolve_modelo':^30}")
    out.append(f"{'':22} | {'erro':>5} {'ok':>4} {'texto≠estr':>10} {'extra':>6} | {'erro':>5} {'ok':>4} {'texto≠estr':>10} {'extra':>6}")
    for t in tipos:
        a, b = tab[(t, "devolve_dict")], tab[(t, "devolve_modelo")]
        out.append(f"{t:22} | {a['erro']:>5} {a['ok']:>4} {a['divergente']:>10} {a['extra_no_texto']:>6} | "
                   f"{b['erro']:>5} {b['ok']:>4} {b['divergente']:>10} {b['extra_no_texto']:>6}")
    tot = {tool: Counter() for tool in TOOLS}
    for (t, tool), c in tab.items():
        tot[tool].update(c)
    out.append("")
    for tool, c in tot.items():
        out.append(f"{tool}: {c['erro']} erro, {c['ok']} ok, texto diferente do estruturado em {c['divergente']} de {c['ok']}, "
                   f"campo extra no texto em {c['extra_no_texto']}, no estruturado em {c['extra_no_estruturado']}")
    c = tab[("campo_extra", "devolve_dict_sem_extra")]
    out.append(f"devolve_dict_sem_extra (extra=\"forbid\"), tipo campo_extra: {c['erro']} erro de {c['n']}")
    out.append("")
    out.append("exemplos (devolve_dict):")
    for t in ("fc_texto", "campo_extra", "fc_decimal_exato", "spo2_zero"):
        l = next(x for x in linhas if x["tipo"] == t and x["tool"] == "devolve_dict")
        out.append(f"  {t}: content={l['texto']}")
        out.append(f"  {' ' * len(t)}  structured_content={json.dumps(l.get('estruturado'), ensure_ascii=False)}")
    texto = "\n".join(out)
    print(texto)

    (AQUI / "results").mkdir(exist_ok=True)
    (AQUI / "results" / "saida.txt").write_text(texto + "\n", encoding="utf-8")
    resultado = {
        "versoes": {"mcp": version("mcp"), "pydantic": version("pydantic")},
        "por_tipo": {f"{t}|{tool}": dict(c) for (t, tool), c in tab.items()},
        "total": {tool: dict(c) for tool, c in tot.items()},
    }
    (AQUI / "results" / "resultado.json").write_text(json.dumps(resultado, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
