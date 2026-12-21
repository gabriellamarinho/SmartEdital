from types import SimpleNamespace

import httpx
import pytest
from openai import BadRequestError

from app.core.config import settings
from app.core.llmClient import LLMClient, LLMError, normalizar_mensagens


def bad_request(body: str) -> BadRequestError:
    response = httpx.Response(
        400,
        request=httpx.Request("POST", "http://provider/v1/chat/completions"),
        text=body,
    )
    return BadRequestError("HTTP 400", response=response, body=None)


def response(text: str = "OK", finish_reason: str = "stop"):
    message = SimpleNamespace(content=text)
    choice = SimpleNamespace(message=message, finish_reason=finish_reason)
    return SimpleNamespace(choices=[choice])


@pytest.fixture
def llm(monkeypatch):
    monkeypatch.setattr(settings, "LLM_PROVIDER", "nvidia")
    monkeypatch.setattr(settings, "NVIDIA_API_KEY", "test-key")
    monkeypatch.setattr(settings, "LLM_ENABLE_THINKING", False)
    return LLMClient()


def test_normaliza_conversa_com_assistente_inicial_e_mensagens_consecutivas():
    mensagens = [
        {"role": "system", "content": "Regras"},
        {"role": "assistant", "content": "Faça uma pergunta."},
        {"role": "user", "content": "Oi"},
        {"role": "user", "content": "E o prazo?"},
        {"role": "assistant", "content": ""},
    ]

    assert normalizar_mensagens(mensagens) == [
        {"role": "system", "content": "Regras"},
        {"role": "user", "content": "Oi\n\nE o prazo?"},
    ]


def test_400_de_extra_body_repete_sem_o_parametro(llm):
    chamadas = []

    def create(**kwargs):
        chamadas.append(kwargs)
        if "extra_body" in kwargs:
            raise bad_request("modelo rejeitou chat_template_kwargs")
        return response("resposta")

    llm.client.chat.completions.create = create
    assert llm.chat("oi") == "resposta"
    assert "extra_body" in chamadas[0]
    assert "extra_body" not in chamadas[1]
    assert llm.extra_body is None

    llm.chat("de novo")
    assert len(chamadas) == 3
    assert "extra_body" not in chamadas[2]


def test_erro_de_funcao_degradada_nao_repete_requisicao(llm):
    chamadas = []

    def create(**kwargs):
        chamadas.append(kwargs)
        raise bad_request("Function id abc: DEGRADED function cannot be invoked")

    llm.client.chat.completions.create = create
    with pytest.raises(LLMError) as error:
        llm.chat("oi")

    assert len(chamadas) == 1
    assert "DEGRADED function cannot be invoked" in str(error.value)
    assert error.value.status_code == 400
    assert error.value.http_status == 502


def test_resposta_vazia_por_falta_de_tokens_vira_erro_claro(llm):
    llm.client.chat.completions.create = lambda **kwargs: response("", finish_reason="length")
    with pytest.raises(LLMError, match="terminou os tokens"):
        llm.chat("oi")


def test_remove_bloco_think_da_resposta(llm):
    llm.client.chat.completions.create = lambda **kwargs: response("<think>pensando</think>{\"a\": 1}")
    assert llm.chat("oi") == '{"a": 1}'


def test_complete_with_tools_preserva_mensagens_de_ferramenta(llm):
    captured = {}
    expected = response()

    def create(**kwargs):
        captured.update(kwargs)
        return expected

    llm.client.chat.completions.create = create
    messages = [
        {"role": "user", "content": "Pergunta"},
        {"role": "assistant", "tool_calls": [{"id": "c1", "type": "function"}]},
        {"role": "tool", "tool_call_id": "c1", "content": "Resultado"},
    ]
    tools = [{"type": "function", "function": {"name": "buscar"}}]

    assert llm.complete_with_tools(messages, tools) is expected
    assert captured["messages"] == messages
    assert captured["tools"] == tools
    assert captured["tool_choice"] == "auto"
    assert captured["stream"] is False
