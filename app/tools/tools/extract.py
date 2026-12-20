"""Ferramenta `extrair_edital`: RAG + LLM -> EditalExtraido (Pydantic)."""
import re
from pathlib import Path
from typing import Dict, List, Optional

from app.core.extractor import (
    Edital,
    EditalExtractor,
    ExtractionError,
    load_saved,
    save_extraction,
)
from app.core.llmClient import LLMError
from app.core.pdfProcessor import process_pdf
from app.schemas.edital import DataImportante, EditalExtraido, EditalResumo
from app.tools.tools.watcher import EXTRACTIONS_DIR, listar_novos_editais, localizar_pdf

_URL_RE = re.compile(r"https?://[^\s)>\]]+")


def _vazio(ed: Edital) -> bool:
    """Extrações antigas em branco (testes) não contam como 'já extraído'."""
    return not any([ed.titulo, ed.numero_edital, ed.objeto, ed.requisitos,
                    ed.documentos_exigidos, ed.cronograma])


def converter(ed: Edital, doc_id: str, arquivo: Optional[str] = None) -> EditalExtraido:
    """Edital (saída do extrator RAG) -> EditalExtraido (contrato da API / front)."""
    link = None
    if ed.como_se_inscrever:
        achado = _URL_RE.search(ed.como_se_inscrever)
        link = achado.group(0).rstrip(".,;") if achado else None

    return EditalExtraido(
        doc_id=doc_id,
        arquivo_origem=arquivo,
        titulo=ed.titulo or ed.numero_edital or arquivo or "Edital sem título",
        orgao_responsavel=ed.orgao or "Não informado",
        resumo=ed.objeto or "",
        datas_importantes=[
            DataImportante(evento=e.etapa, data=e.data or "Sem data") for e in ed.cronograma
        ],
        requisitos_elegibilidade=ed.requisitos,
        documentos_exigidos=ed.documentos_exigidos,
        valor_bolsa_ou_beneficio=ed.valor_beneficio,
        link_inscricao=link,
        numero_edital=ed.numero_edital,
        publico_alvo=ed.publico_alvo,
        vagas=ed.vagas,
        criterios_selecao=ed.criterios_selecao,
        como_se_inscrever=ed.como_se_inscrever,
        recursos_e_contato=ed.recursos_e_contato,
    )


def carregar_edital(doc_id: str) -> Optional[EditalExtraido]:
    """Extração já salva em disco (ou None)."""
    salvo = load_saved(doc_id)
    if salvo is None or _vazio(salvo):
        return None
    pdf = localizar_pdf(doc_id)
    return converter(salvo, doc_id, pdf.name if pdf else None)


def listar_editais_extraidos() -> List[EditalResumo]:
    itens = []
    for p in sorted(EXTRACTIONS_DIR.glob("*.json"), key=lambda x: x.stat().st_mtime, reverse=True):
        ed = carregar_edital(p.stem)
        if ed:
            itens.append(EditalResumo(
                doc_id=p.stem,
                titulo=ed.titulo,
                orgao_responsavel=ed.orgao_responsavel,
                arquivo_origem=ed.arquivo_origem,
            ))
    return itens


def extrair_edital(doc_id: str, rag, llm, forcar: bool = False) -> EditalExtraido:
    """Indexa o PDF (se preciso), extrai os campos, valida com Pydantic e salva."""
    if not forcar:
        pronto = carregar_edital(doc_id)
        if pronto:
            return pronto

    pdf = garantir_indexado(doc_id, rag)

    resultado = EditalExtractor(rag, llm).extract(doc_id)
    save_extraction(doc_id, resultado.edital)
    return converter(resultado.edital, doc_id, pdf.name if pdf else None)


def garantir_indexado(doc_id: str, rag) -> Optional[Path]:
    """Indexa o PDF quando necessário, permitindo perguntas antes da extração estruturada."""
    pdf = localizar_pdf(doc_id)
    if rag.is_indexed(doc_id):
        return pdf
    if pdf is None:
        raise FileNotFoundError(f"PDF do edital {doc_id} não encontrado na pasta monitorada.")

    proc = process_pdf(pdf, doc_id, pdf.name)
    if proc.is_scanned:
        raise ExtractionError(
            "Este PDF parece ser escaneado (sem texto). Use um PDF com texto selecionável ou aplique OCR antes."
        )
    rag.index_document(doc_id, proc.chunks)
    return pdf


def processar_novos_editais(rag, llm) -> List[Dict[str, str]]:
    """Processa PDFs pendentes e para quando o provedor LLM falha."""
    resultados: List[Dict[str, str]] = []
    pendentes = listar_novos_editais()
    for indice, item in enumerate(pendentes):
        base = {"doc_id": item["doc_id"], "arquivo": item["arquivo"]}
        try:
            edital = extrair_edital(item["doc_id"], rag, llm)
            resultados.append(
                {
                    **base,
                    "status": "ok",
                    "titulo": edital.titulo,
                }
            )
        except LLMError as error:
            resultados.append({**base, "status": "erro", "erro": str(error)})
            for restante in pendentes[indice + 1 :]:
                resultados.append(
                    {
                        "doc_id": restante["doc_id"],
                        "arquivo": restante["arquivo"],
                        "status": "nao_processado",
                    }
                )
            break
        except (ExtractionError, FileNotFoundError) as error:
            resultados.append({**base, "status": "erro", "erro": str(error)})
    return resultados
