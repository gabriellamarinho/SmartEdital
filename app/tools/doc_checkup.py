import json
from pathlib import Path
from uuid import uuid4
from app.schemas.edital import EditalExtraido
from app.schemas.checkup import CheckupDocumentos, ItemChecklist

CHECKUP_DIR = Path("data/docs_usuario")


def criar_checklist_do_edital(edital: EditalExtraido) -> CheckupDocumentos:
    CHECKUP_DIR.mkdir(parents=True, exist_ok=True)
    itens = [
        ItemChecklist(id=str(uuid4())[:8], nome_documento=doc)
        for doc in edital.documentos_exigidos
    ]
    checklist = CheckupDocumentos(
        doc_id=edital.doc_id or "sem-id",
        titulo_edital=edital.titulo,
        itens=itens,
    )
    _salvar_checklist(checklist)
    return checklist


def _caminho_checklist(doc_id: str) -> Path:
    return CHECKUP_DIR / f"{doc_id}_checklist.json"


def _salvar_checklist(checklist: CheckupDocumentos) -> None:
    _caminho_checklist(checklist.doc_id).write_text(
        checklist.model_dump_json(indent=2, ensure_ascii=False),
        encoding="utf-8",
    )


def carregar_checklist(doc_id: str) -> CheckupDocumentos:
    path = _caminho_checklist(doc_id)
    return CheckupDocumentos.model_validate_json(path.read_text(encoding="utf-8"))


def validar_pdf_enviado(nome_exigido: str, texto_pdf: str, llm_client) -> dict:
    prompt = f"""
Verifique se o texto extraído abaixo corresponde ao documento exigido: "{nome_exigido}".
Responda APENAS em JSON válido:
{{
  "valido": true ou false,
  "observacao": "explicação objetiva do motivo ou possíveis problemas (ex.: sem assinatura, vencido, documento errado)"
}}

Trecho do PDF:
{texto_pdf[:4000]}
"""
    return json.loads(llm_client.chat(prompt))