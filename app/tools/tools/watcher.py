"""Ferramenta `listar_novos_editais`: acompanha a pasta de editais (inbox)."""
import hashlib
import re
from functools import lru_cache
from pathlib import Path
from typing import Dict, List, Optional

from app.core.config import settings
from app.core.extractor import load_saved

INBOX_DIR = Path(settings.INBOX_DIR)
EXTRACTIONS_DIR = Path(settings.EXTRACTION_DIR)


def calcular_sha256(caminho: Path) -> str:
    h = hashlib.sha256()
    with caminho.open("rb") as f:
        for bloco in iter(lambda: f.read(8192), b""):
            h.update(bloco)
    return h.hexdigest()[:16]  # mesmo id curto usado pelo pdfProcessor


@lru_cache(maxsize=512)
def _sha_cache(caminho: str, mtime_ns: int, tamanho: int) -> str:
    return calcular_sha256(Path(caminho))


def _id_do_arquivo(pdf: Path) -> str:
    """Hash com cache (invalida se o arquivo mudar), p/ não reler todos os PDFs a cada requisição."""
    st = pdf.stat()
    return _sha_cache(str(pdf), st.st_mtime_ns, st.st_size)


def id_do_conteudo(conteudo: bytes) -> str:
    return hashlib.sha256(conteudo).hexdigest()[:16]


def _extracao_util(doc_id: str) -> bool:
    salvo = load_saved(doc_id)
    return salvo is not None and not salvo.vazio()


def listar_novos_editais() -> List[Dict[str, str]]:
    """PDFs sem uma extração válida; JSON vazio/corrompido continua pendente."""
    INBOX_DIR.mkdir(parents=True, exist_ok=True)
    EXTRACTIONS_DIR.mkdir(parents=True, exist_ok=True)

    ja_processados = {p.stem for p in EXTRACTIONS_DIR.glob("*.json") if _extracao_util(p.stem)}
    novos = []
    for pdf in sorted(INBOX_DIR.glob("*.pdf")):
        doc_id = _id_do_arquivo(pdf)
        if doc_id not in ja_processados:
            novos.append({"doc_id": doc_id, "arquivo": pdf.name, "caminho": str(pdf)})
    return novos


def salvar_na_inbox(nome_original: str, conteudo: bytes) -> Dict[str, str]:
    """Grava o PDF na pasta monitorada (nome sanitizado, sem sobrescrever outro arquivo)."""
    INBOX_DIR.mkdir(parents=True, exist_ok=True)
    doc_id = id_do_conteudo(conteudo)
    base = re.sub(r"[^A-Za-z0-9._-]", "_", Path(nome_original).name)
    if not base.lower().endswith(".pdf"):
        base += ".pdf"

    destino = INBOX_DIR / base
    if destino.exists() and _id_do_arquivo(destino) != doc_id:
        destino = INBOX_DIR / f"{destino.stem}_{doc_id}.pdf"  # mesmo nome, conteúdo diferente
    if not destino.exists():
        destino.write_bytes(conteudo)
    return {"doc_id": doc_id, "arquivo": destino.name, "caminho": str(destino)}


def localizar_pdf(doc_id: str) -> Optional[Path]:
    """Acha o PDF de um doc_id na inbox ou nos uploads do Streamlit."""
    for pasta in (INBOX_DIR, Path(settings.UPLOAD_DIR)):
        if not pasta.exists():
            continue
        for pdf in pasta.glob("*.pdf"):
            if pdf.name.startswith(f"{doc_id}_") or _id_do_arquivo(pdf) == doc_id:
                return pdf
    return None
