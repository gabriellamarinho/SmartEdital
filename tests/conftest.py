import os

os.environ.setdefault("NVIDIA_API_KEY", "chave-de-teste")

import pytest
from fastapi.testclient import TestClient
from langchain_core.documents import Document
from reportlab.pdfgen import canvas

from app.api import checkup as checkup_api
from app.core.config import settings
from app.deps import get_llm, get_rag
from app.main import app
from app.tools.tools import doc_checkup, extract as extract_tool, watcher

EDITAL_JSON = """{
  "numero_edital": "Edital nº 12/2026", "orgao": "Pró-Reitoria", "titulo": "Auxílio Moradia 2026.1",
  "objeto": "Concessão de auxílio a estudantes.", "valor_beneficio": "R$ 300,00 mensais",
  "cronograma": [{"etapa": "Inscrição", "data": "10/03/2026 a 20/03/2026"}],
  "requisitos": ["Renda per capita de até 1,5 salário mínimo (p. 3)"],
  "documentos_exigidos": ["Documento de identidade (p. 4)", "Comprovante de residência (p. 4)"]
}"""


class FakeRAG:
    def __init__(self):
        self.indexados = set()

    def is_indexed(self, doc_id):
        return doc_id in self.indexados

    def index_document(self, doc_id, chunks):
        self.indexados.add(doc_id)
        return True

    def _resultado(self):
        return [(Document(page_content="Trecho do edital.", metadata={"page": 1, "chunk_id": 0}), 0.9)]

    def retrieve_many(self, doc_id, questions, k_each):
        return self._resultado()

    def query(self, doc_id, question, k=5):
        return self._resultado()


class FakeLLM:
    def __init__(self, respostas):
        self.respostas = list(respostas)
        self.chamadas = 0

    def _proxima(self):
        self.chamadas += 1
        resposta = self.respostas.pop(0) if len(self.respostas) > 1 else self.respostas[0]
        if isinstance(resposta, Exception):
            raise resposta
        return resposta

    def complete(self, messages, temperature=0.1, max_tokens=4096):
        return self._proxima()

    def chat(self, prompt, temperature=0.1, max_tokens=4096):
        return self._proxima()


def pdf_bytes(tmp_path, texto="Edital de teste. Inscrições de 10 a 20 de março. " * 20) -> bytes:
    caminho = tmp_path / "gerado.pdf"
    documento = canvas.Canvas(str(caminho))
    y = 800
    for inicio in range(0, len(texto), 90):
        documento.drawString(40, y, texto[inicio : inicio + 90])
        y -= 14
    documento.save()
    return caminho.read_bytes()


@pytest.fixture
def ambiente(tmp_path, monkeypatch):
    inbox, extracoes, checkup = tmp_path / "inbox", tmp_path / "extracoes", tmp_path / "checkup"
    for pasta in (inbox, extracoes, checkup):
        pasta.mkdir()
    monkeypatch.setattr(settings, "EXTRACTION_DIR", str(extracoes))
    monkeypatch.setattr(settings, "UPLOAD_DIR", str(tmp_path / "uploads"))
    monkeypatch.setattr(watcher, "INBOX_DIR", inbox)
    monkeypatch.setattr(watcher, "EXTRACTIONS_DIR", extracoes)
    monkeypatch.setattr(extract_tool, "EXTRACTIONS_DIR", extracoes)
    monkeypatch.setattr(doc_checkup, "CHECKUP_DIR", checkup)
    monkeypatch.setattr(checkup_api, "CHECKUP_DIR", checkup)
    return tmp_path


@pytest.fixture
def api(ambiente):
    rag = FakeRAG()
    app.dependency_overrides[get_rag] = lambda: rag
    estado = {"llm": FakeLLM([EDITAL_JSON])}
    app.dependency_overrides[get_llm] = lambda: estado["llm"]

    def definir_llm(*respostas):
        estado["llm"] = FakeLLM(respostas)
        return estado["llm"]

    yield TestClient(app), definir_llm, ambiente
    app.dependency_overrides.clear()
