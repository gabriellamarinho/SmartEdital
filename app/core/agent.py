"""Loop agêntico para consultas a editais, com ferramentas validadas por Pydantic."""
import json
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Type

from pydantic import BaseModel, Field, ValidationError

from app.core.config import settings
from app.core.context import format_context
from app.core.extractor import Edital

MAX_AGENT_ITERATIONS = 5
MAX_AGENT_TOOL_CALLS = 8
MAX_TOOL_RESULT_CHARS = 6000

AGENT_SYSTEM_PROMPT = """Você é o assistente do SmartEdital. Responda em português usando apenas
informações do edital recuperadas pelas ferramentas ou os dados estruturados fornecidos por elas.
Escolha as ferramentas necessárias para cada solicitação; use buscar_trechos_edital quando precisar
consultar o conteúdo do PDF. Não invente prazos nem dados ausentes. Para criar um lembrete, chame
preparar_lembrete somente quando tiver título e data/hora ISO; essa ferramenta apenas solicita
confirmação humana. Nunca diga que o arquivo foi criado antes da confirmação explícita do usuário.
Não tente executar código ou chamar ferramentas fora da lista permitida."""


class BuscarTrechosArgs(BaseModel):
    """Argumentos validados para recuperar trechos do edital pelo RAG."""

    consulta: str = Field(..., min_length=2, max_length=500, description="Pergunta ou assunto para busca no edital")
    quantidade: int = Field(default=5, ge=1, le=10, description="Número de trechos, entre 1 e 10")


class ConsultarDadosArgs(BaseModel):
    """Argumentos para consultar os campos da extração estruturada."""

    incluir_cronograma: bool = Field(default=True, description="Inclui prazos e etapas extraídos")


class ListarPrazosArgs(BaseModel):
    """Ferramenta sem argumentos para listar prazos já extraídos do edital."""


class PrepararLembreteArgs(BaseModel):
    """Argumentos validados para propor um lembrete, sem gerar ou salvar o arquivo."""

    titulo: str = Field(..., min_length=1, max_length=200, description="Título do lembrete")
    data_inicio: str = Field(..., min_length=16, max_length=25, description="Data/hora ISO, por exemplo 2026-12-21T10:30")
    data_fim: Optional[str] = Field(default=None, description="Data/hora final ISO opcional")
    descricao: str = Field(default="", max_length=2000, description="Descrição opcional")
    local: Optional[str] = Field(default=None, max_length=200, description="Local opcional")


@dataclass
class AgentContext:
    doc_id: str
    rag: Any
    edital: Optional[Edital]
    pending_reminders: List[dict] = field(default_factory=list)


ToolHandler = Callable[[BaseModel, AgentContext], str]


def _buscar_trechos(args: BaseModel, context: AgentContext) -> str:
    """Busca trechos do PDF; o agente decide quando esta busca é necessária."""
    params = BuscarTrechosArgs.model_validate(args)
    results = context.rag.query(context.doc_id, params.consulta, k=params.quantidade)
    if not results:
        return "Nenhum trecho relevante foi encontrado no edital."
    return format_context(results, settings.MAX_CONTEXT_CHARS)


def _consultar_dados(args: BaseModel, context: AgentContext) -> str:
    """Retorna dados estruturados da extração, caso ela já tenha sido realizada."""
    params = ConsultarDadosArgs.model_validate(args)
    if context.edital is None:
        return "O edital ainda não possui extração estruturada. Use buscar_trechos_edital para consultar o PDF."
    dados = context.edital.model_dump(exclude={"cronograma"} if not params.incluir_cronograma else set())
    return json.dumps(dados, ensure_ascii=False)


def _listar_prazos(args: BaseModel, context: AgentContext) -> str:
    """Lista as etapas e datas presentes na extração estruturada do edital."""
    ListarPrazosArgs.model_validate(args)
    if context.edital is None:
        return "O edital ainda não possui extração estruturada; não há prazos extraídos para listar."
    prazos = [item.model_dump() for item in context.edital.cronograma]
    return json.dumps(prazos, ensure_ascii=False) if prazos else "Nenhum prazo consta na extração estruturada."


def _solicitar_confirmacao(args: BaseModel, context: AgentContext) -> str:
    """Registra um rascunho na fila da execução; não gera arquivo sem confirmação humana."""
    params = PrepararLembreteArgs.model_validate(args)
    context.pending_reminders.append(params.model_dump())
    return json.dumps(context.pending_reminders[-1], ensure_ascii=False)


@dataclass(frozen=True)
class ToolDefinition:
    name: str
    description: str
    args_model: Type[BaseModel]
    handler: ToolHandler
    requires_confirmation: bool = False


TOOLS = (
    ToolDefinition(
        "buscar_trechos_edital",
        "Busca semanticamente trechos do PDF do edital. Use para perguntas cujo conteúdo não esteja nos dados estruturados.",
        BuscarTrechosArgs,
        _buscar_trechos,
    ),
    ToolDefinition(
        "consultar_dados_edital",
        "Consulta os dados estruturados extraídos do edital atualmente aberto.",
        ConsultarDadosArgs,
        _consultar_dados,
    ),
    ToolDefinition(
        "listar_prazos_edital",
        "Lista o cronograma e prazos da extração estruturada do edital.",
        ListarPrazosArgs,
        _listar_prazos,
    ),
    ToolDefinition(
        "preparar_lembrete",
        "Propõe um lembrete .ics. Não gera arquivo; a interface exige confirmação humana antes da ação.",
        PrepararLembreteArgs,
        _solicitar_confirmacao,
        requires_confirmation=True,
    ),
)

_TOOLS_BY_NAME = {tool.name: tool for tool in TOOLS}
LLM_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": tool.name,
            "description": tool.description,
            "parameters": tool.args_model.model_json_schema(),
        },
    }
    for tool in TOOLS
]


def _value(obj: Any, name: str, default: Any = None) -> Any:
    if isinstance(obj, dict):
        return obj.get(name, default)
    return getattr(obj, name, default)


def _dump_tool_call(tool_call: Any) -> dict:
    if hasattr(tool_call, "model_dump"):
        return tool_call.model_dump(exclude_none=True)
    return tool_call


def run_agent_turn(
    question: str,
    history: List[Dict[str, str]],
    context: AgentContext,
    llm: Any,
) -> dict:
    """Executa um turno com até cinco iterações e oito chamadas de ferramentas."""
    history_limit = max(0, 2 * settings.HISTORY_TURNS)
    messages: List[dict] = [
        {"role": "system", "content": AGENT_SYSTEM_PROMPT},
        *(history[-history_limit:] if history_limit else []),
        {"role": "user", "content": question},
    ]
    trace: List[dict] = []
    tool_calls_count = 0
    step_count = 0

    for iteration in range(1, MAX_AGENT_ITERATIONS + 1):
        response = llm.complete_with_tools(messages, LLM_TOOLS)
        choice = response.choices[0]
        message = choice.message
        tool_calls = _value(message, "tool_calls", []) or []
        if not tool_calls:
            answer = (_value(message, "content", "") or "").strip()
            return {
                "answer": answer or "Não foi possível gerar uma resposta para esta solicitação.",
                "trace": trace,
                "iterations": iteration,
                "pending_reminder": None,
            }

        messages.append({
            "role": "assistant",
            "content": _value(message, "content"),
            "tool_calls": [_dump_tool_call(call) for call in tool_calls],
        })

        for call in tool_calls:
            tool_calls_count += 1
            function = _value(call, "function", {})
            name = _value(function, "name", "")
            raw_arguments = _value(function, "arguments", "{}")
            call_id = _value(call, "id", f"tool-{tool_calls_count}")
            if tool_calls_count > MAX_AGENT_TOOL_CALLS:
                step_count += 1
                trace.append({
                    "step": step_count,
                    "iteration": iteration,
                    "tool": name,
                    "arguments": raw_arguments,
                    "result": "Limite de chamadas de ferramentas atingido.",
                })
                return {
                    "answer": "A execução atingiu o limite de segurança de chamadas. Tente reformular a solicitação.",
                    "trace": trace,
                    "iterations": iteration,
                    "pending_reminder": None,
                }

            definition = _TOOLS_BY_NAME.get(name)
            if definition is None:
                result = f"Ferramenta não permitida: {name}"
                step_count += 1
                trace.append({"step": step_count, "iteration": iteration, "tool": name, "arguments": raw_arguments, "result": result})
                messages.append({"role": "tool", "tool_call_id": call_id, "content": result})
                continue

            try:
                parsed = json.loads(raw_arguments)
                validated_args = definition.args_model.model_validate(parsed)
            except (json.JSONDecodeError, ValidationError) as error:
                result = f"Argumentos inválidos: {error}"
                step_count += 1
                trace.append({"step": step_count, "iteration": iteration, "tool": name, "arguments": raw_arguments, "result": result})
                messages.append({"role": "tool", "tool_call_id": call_id, "content": result})
                continue

            if definition.requires_confirmation:
                pending = json.loads(definition.handler(validated_args, context))
                step_count += 1
                trace.append({
                    "step": step_count,
                    "iteration": iteration,
                    "tool": name,
                    "arguments": pending,
                    "result": "Rascunho registrado na fila desta execução. Aguardando confirmação humana; nenhum arquivo foi gerado.",
                })
                return {
                    "answer": "Preparei uma proposta de lembrete. Revise os dados abaixo e confirme para gerar o arquivo .ics.",
                    "trace": trace,
                    "iterations": iteration,
                    "pending_reminder": pending,
                }

            result = definition.handler(validated_args, context)
            step_count += 1
            trace.append({
                "step": step_count,
                "iteration": iteration,
                "tool": name,
                "arguments": validated_args.model_dump(),
                "result": result[:MAX_TOOL_RESULT_CHARS],
            })
            messages.append({"role": "tool", "tool_call_id": call_id, "content": result[:MAX_TOOL_RESULT_CHARS]})

    return {
        "answer": "A execução atingiu o limite de iterações sem concluir. Tente uma pergunta mais específica.",
        "trace": trace,
        "iterations": MAX_AGENT_ITERATIONS,
        "pending_reminder": None,
    }
