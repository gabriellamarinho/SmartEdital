"""Checkup de documentos: checklist do edital, validação dos PDFs enviados e exportação."""
import re
from datetime import date
from pathlib import Path
from uuid import uuid4

from app.core.config import settings
from app.core.extractor import parse_json_response
from app.schemas.checkup import CheckupDocumentos, ItemChecklist
from app.schemas.edital import EditalExtraido

CHECKUP_DIR = Path(settings.CHECKUP_DIR)
_ID_RE = re.compile(r"^[A-Za-z0-9_-]+$")


def validar_id(valor: str) -> str:
    """Impede path traversal: ids de URL viram parte de nomes de arquivo."""
    if not _ID_RE.match(valor or ""):
        raise ValueError("Identificador inválido.")
    return valor


def _caminho_checklist(doc_id: str) -> Path:
    return CHECKUP_DIR / f"{validar_id(doc_id)}_checklist.json"


def _salvar_checklist(checklist: CheckupDocumentos) -> None:
    CHECKUP_DIR.mkdir(parents=True, exist_ok=True)
    _caminho_checklist(checklist.doc_id).write_text(
        checklist.model_dump_json(indent=2), encoding="utf-8"
    )


def carregar_checklist(doc_id: str) -> CheckupDocumentos:
    path = _caminho_checklist(doc_id)
    return CheckupDocumentos.model_validate_json(path.read_text(encoding="utf-8"))


def criar_checklist_do_edital(edital: EditalExtraido, refazer: bool = False) -> CheckupDocumentos:
    """Cria o checklist a partir de `documentos_exigidos`.

    Idempotente: se já existe, devolve o existente (preserva status e uploads),
    a menos que `refazer=True`.
    """
    doc_id = validar_id(edital.doc_id or "sem-id")
    if not refazer and _caminho_checklist(doc_id).exists():
        return carregar_checklist(doc_id)

    checklist = CheckupDocumentos(
        doc_id=doc_id,
        titulo_edital=edital.titulo,
        itens=[
            ItemChecklist(id=uuid4().hex[:8], nome_documento=doc)
            for doc in edital.documentos_exigidos
        ],
    )
    _salvar_checklist(checklist)
    return checklist


def nome_seguro(nome: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]", "_", Path(nome or "documento.pdf").name)


def validar_pdf_enviado(nome_exigido: str, texto_pdf: str, llm_client) -> dict:
    prompt = f"""
Verifique se o texto extraído abaixo corresponde ao documento exigido: "{nome_exigido}".
Data de hoje: {date.today().isoformat()} (use-a para avaliar validade/vencimento).
Responda APENAS em JSON válido:
{{
  "valido": true ou false,
  "observacao": "explicação objetiva do motivo ou possíveis problemas (ex.: sem assinatura, vencido, documento errado)"
}}

Trecho do PDF:
{texto_pdf[:4000]}
"""
    dados = parse_json_response(llm_client.chat(prompt))
    return {"valido": bool(dados.get("valido")), "observacao": str(dados.get("observacao") or "")}
