import json
from types import SimpleNamespace

from app.core.llmClient import LLMError
from app.deps import get_llm
from app.main import app
from tests.conftest import EDITAL_JSON, FakeLLM, pdf_bytes

ORIGEM = {"Origin": "http://localhost:5173"}


def _upload(client, tmp_path, nome="edital.pdf"):
    response = client.post(
        "/editais/upload",
        files={"arquivo": (nome, pdf_bytes(tmp_path), "application/pdf")},
    )
    assert response.status_code == 200, response.text
    return response.json()["doc_id"]


def test_fluxo_upload_extracao_formulario_e_checkup(api):
    client, definir_llm, tmp = api
    doc_id = _upload(client, tmp)

    assert [item["doc_id"] for item in client.get("/editais/novos").json()["novos_editais"]] == [doc_id]
    assert client.get(f"/editais/{doc_id}").status_code == 404

    response = client.post(f"/editais/{doc_id}/extrair")
    assert response.status_code == 200, response.text
    edital = response.json()
    assert edital["titulo"] == "Auxílio Moradia 2026.1"
    assert len(edital["documentos_exigidos"]) == 2
    assert client.get(f"/editais/{doc_id}").json()["orgao_responsavel"] == "Pró-Reitoria"
    assert client.get("/editais/novos").json()["novos_editais"] == []
    assert [item["doc_id"] for item in client.get("/editais").json()] == [doc_id]

    response = client.post("/checkup/gerar", json={"doc_id": doc_id})
    assert response.status_code == 200, response.text
    assert len(response.json()["itens"]) == 2

    definir_llm(json.dumps({
        "status": "PARCIAL",
        "score_aderencia": 60,
        "criterios_atendidos": ["a"],
        "pendencias_ou_riscos": ["b"],
        "proximos_passos": ["c"],
        "justificativa": "ok",
    }))
    response = client.post(
        "/elegibilidade",
        json={
            "doc_id": doc_id,
            "respostas": [{"requisito": "Renda per capita", "situacao": "ATENDIDO"}],
        },
    )
    assert response.status_code == 200, response.text
    assert response.json()["status"] == "PARCIAL"


def test_json_vazio_nao_vira_extracao_salva(api):
    client, definir_llm, tmp = api
    doc_id = _upload(client, tmp)
    definir_llm("{}")

    response = client.post(f"/editais/{doc_id}/extrair")
    assert response.status_code == 422
    assert "sem dados úteis" in response.json()["detail"]
    assert not list((tmp / "extracoes").glob("*.json"))
    assert len(client.get("/editais/novos").json()["novos_editais"]) == 1


def test_json_vazio_ja_salvo_continua_pendente(api):
    client, _, tmp = api
    doc_id = _upload(client, tmp)
    (tmp / "extracoes" / f"{doc_id}.json").write_text("{}", encoding="utf-8")

    assert [item["doc_id"] for item in client.get("/editais/novos").json()["novos_editais"]] == [doc_id]
    assert client.get(f"/editais/{doc_id}").status_code == 404
    assert client.get("/editais").json() == []


def test_resposta_embrulhada_do_modelo_e_aceita(api):
    client, definir_llm, tmp = api
    doc_id = _upload(client, tmp)
    definir_llm('```json\n{"edital": ' + EDITAL_JSON + '}\n```')
    assert client.post(f"/editais/{doc_id}/extrair").status_code == 200


def test_erro_llm_vira_json_com_cors(api):
    client, definir_llm, tmp = api
    doc_id = _upload(client, tmp)
    definir_llm(EDITAL_JSON)
    assert client.post(f"/editais/{doc_id}/extrair").status_code == 200

    definir_llm(LLMError("Falha ao chamar o LLM: HTTP 400 — resposta: função degradada", status_code=400))
    response = client.post(
        f"/editais/{doc_id}/perguntar",
        json={"pergunta": "Qual o prazo?"},
        headers=ORIGEM,
    )
    assert response.status_code == 502
    assert "função degradada" in response.json()["detail"]
    assert response.headers["access-control-allow-origin"] == ORIGEM["Origin"]


def test_erro_inesperado_nao_expoe_detalhes_e_tem_cors(api):
    client, definir_llm, tmp = api
    doc_id = _upload(client, tmp)
    definir_llm(EDITAL_JSON)
    assert client.post(f"/editais/{doc_id}/extrair").status_code == 200

    class LLMQuebrado(FakeLLM):
        def complete(self, *args, **kwargs):
            raise ZeroDivisionError("detalhe interno")

    app.dependency_overrides[get_llm] = lambda: LLMQuebrado([""])
    response = client.post(
        f"/editais/{doc_id}/perguntar",
        json={"pergunta": "oi"},
        headers=ORIGEM,
    )
    assert response.status_code == 500
    assert "Erro interno inesperado" in response.json()["detail"]
    assert "detalhe interno" not in response.json()["detail"]
    assert response.headers["access-control-allow-origin"] == ORIGEM["Origin"]


def test_perguntas_indexa_pdf_sem_extracao_previa(api):
    client, definir_llm, tmp = api
    doc_id = _upload(client, tmp)
    definir_llm("O prazo é 20/03 (p. 1).")
    response = client.post(
        f"/editais/{doc_id}/perguntar",
        json={
            "pergunta": "Qual o prazo?",
            "historico": [
                {"role": "assistant", "content": "Faça uma pergunta sobre o edital."},
                {"role": "user", "content": "Qual o prazo?"},
            ],
        },
    )
    assert response.status_code == 200, response.text
    assert response.json()["resposta"].startswith("O prazo")


def test_agente_lista_prazos_usando_schema_interno_da_extracao(api):
    client, _, tmp = api
    doc_id = _upload(client, tmp)
    assert client.post(f"/editais/{doc_id}/extrair").status_code == 200

    class LLMComFerramentas:
        def __init__(self):
            self.respostas = iter([
                SimpleNamespace(choices=[SimpleNamespace(message={
                    "content": None,
                    "tool_calls": [{
                        "id": "call-1",
                        "type": "function",
                        "function": {"name": "listar_prazos_edital", "arguments": "{}"},
                    }],
                })]),
                SimpleNamespace(choices=[SimpleNamespace(message={
                    "content": "O prazo está listado.",
                    "tool_calls": [],
                })]),
            ])

        def complete_with_tools(self, messages, tools):
            return next(self.respostas)

    app.dependency_overrides[get_llm] = LLMComFerramentas

    response = client.post(
        f"/editais/{doc_id}/agente",
        json={"pergunta": "Quais são os prazos?"},
    )
    assert response.status_code == 200, response.text
    assert "Inscrição" in response.json()["trace"][0]["result"]


def test_checkup_e_elegibilidade_sem_extracao_retornam_409(api):
    client, _, tmp = api
    doc_id = _upload(client, tmp)
    checkup = client.post("/checkup/gerar", json={"doc_id": doc_id})
    assert checkup.status_code == 409 and "Importar" in checkup.json()["detail"]
    elegibilidade = client.post(
        "/editais/elegibilidade",
        json={"doc_id": doc_id, "respostas": []},
    )
    assert elegibilidade.status_code == 409


def test_processar_novos_para_quando_provedor_falha(api):
    client, definir_llm, tmp = api
    primeiro = _upload(client, tmp, "a.pdf")
    response = client.post(
        "/editais/upload",
        files={
            "arquivo": (
                "b.pdf",
                pdf_bytes(tmp, "Outro edital totalmente diferente. " * 30),
                "application/pdf",
            )
        },
    )
    assert response.status_code == 200
    segundo = response.json()["doc_id"]
    assert primeiro != segundo

    definir_llm(LLMError("HTTP 401 — chave inválida", status_code=401))
    resultados = client.post("/editais/processar-novos").json()["resultados"]
    assert sorted(item["status"] for item in resultados) == ["erro", "nao_processado"]

    definir_llm(EDITAL_JSON)
    resultados = client.post("/editais/processar-novos").json()["resultados"]
    assert [item["status"] for item in resultados] == ["ok", "ok"]
    assert client.get("/editais/novos").json()["novos_editais"] == []
