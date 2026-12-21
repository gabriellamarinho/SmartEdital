import json
from types import SimpleNamespace

from app.core.agent import AgentContext, run_agent_turn
from app.core.config import settings


class FakeLLM:
    def __init__(self, responses):
        self.responses = iter(responses)
        self.requests = []

    def complete_with_tools(self, messages, tools):
        self.requests.append((messages, tools))
        return next(self.responses)


def completion(message):
    return SimpleNamespace(choices=[SimpleNamespace(message=message)])


def tool_call(name, arguments, call_id="call-1"):
    return {
        "id": call_id,
        "type": "function",
        "function": {"name": name, "arguments": json.dumps(arguments)},
    }


def test_agent_uses_rag_tool_and_continues_to_final_answer(monkeypatch):
    monkeypatch.setattr(settings, "HISTORY_TURNS", 2)

    class FakeRAG:
        def __init__(self):
            self.queries = []

        def query(self, doc_id, question, k):
            self.queries.append((doc_id, question, k))
            return []

    rag = FakeRAG()
    llm = FakeLLM([
        completion({"content": None, "tool_calls": [tool_call(
            "buscar_trechos_edital",
            {"consulta": "prazo de inscrição", "quantidade": 3},
        )]}),
        completion({"content": "Não encontrei trechos para responder.", "tool_calls": []}),
    ])
    history = [
        {"role": "user", "content": "antigo"},
        {"role": "assistant", "content": "resposta antiga"},
        {"role": "user", "content": "intermediario"},
        {"role": "assistant", "content": "resposta intermediaria"},
        {"role": "user", "content": "recente"},
        {"role": "assistant", "content": "resposta recente"},
    ]

    result = run_agent_turn("Qual o prazo?", history, AgentContext("edital-1", rag, None), llm)

    assert result["answer"] == "Não encontrei trechos para responder."
    assert result["iterations"] == 2
    assert len(result["trace"]) == 1
    assert rag.queries == [("edital-1", "prazo de inscrição", 3)]
    sent_history = llm.requests[0][0]
    assert [message["content"] for message in sent_history[1:5]] == [
        "intermediario",
        "resposta intermediaria",
        "recente",
        "resposta recente",
    ]
    assert len(llm.requests[0][1]) >= 3


def test_action_tool_waits_for_human_confirmation():
    llm = FakeLLM([
        completion({"content": None, "tool_calls": [tool_call(
            "preparar_lembrete",
            {"titulo": "Inscrição", "data_inicio": "2026-12-22T09:00"},
        )]}),
    ])

    context = AgentContext("edital-1", None, None)
    result = run_agent_turn("Crie um lembrete para inscrição.", [], context, llm)

    assert result["pending_reminder"] == {
        "titulo": "Inscrição",
        "data_inicio": "2026-12-22T09:00",
        "data_fim": None,
        "descricao": "",
        "local": None,
    }
    assert context.pending_reminders == [result["pending_reminder"]]
    assert "confirmação humana" in result["trace"][0]["result"]
    assert result["iterations"] == 1


def test_agent_validates_tool_arguments_before_execution():
    class FakeRAG:
        def query(self, *_args, **_kwargs):
            raise AssertionError("Busca não deve ser executada com argumentos inválidos")

    llm = FakeLLM([
        completion({"content": None, "tool_calls": [tool_call(
            "buscar_trechos_edital",
            {"consulta": "prazo", "quantidade": 11},
        )]}),
        completion({"content": "Argumentos recusados.", "tool_calls": []}),
    ])

    result = run_agent_turn("Qual o prazo?", [], AgentContext("edital-1", FakeRAG(), None), llm)

    assert result["answer"] == "Argumentos recusados."
    assert "Argumentos inválidos" in result["trace"][0]["result"]


def test_agent_para_apos_limite_de_iteracoes():
    call = completion({"content": None, "tool_calls": [tool_call("listar_prazos_edital", {})]})
    llm = FakeLLM([call] * 5 + [completion({"content": "inacessível", "tool_calls": []})])
    result = run_agent_turn("Liste os prazos.", [], AgentContext("edital-1", None, None), llm)

    assert result["iterations"] == 5
    assert len(llm.requests) == 5
    assert "limite de iterações" in result["answer"]
