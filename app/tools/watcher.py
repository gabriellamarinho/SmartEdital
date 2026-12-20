import hashlib
from pathlib import Path
from typing import Dict, List


INBOX_DIR = Path("data/inbox_editais")
EXTRACTIONS_DIR = Path("data/extractions")


def calcular_sha256(caminho: Path) -> str:
    h = hashlib.sha256()
    with caminho.open("rb") as f:
        for bloco in iter(lambda: f.read(8192), b""):
            h.update(bloco)
    return h.hexdigest()[:16]  # mesmo padrão curto de id


def listar_novos_editais() -> List[Dict[str, str]]:
    INBOX_DIR.mkdir(parents=True, exist_ok=True)
    EXTRACTIONS_DIR.mkdir(parents=True, exist_ok=True)

    ja_processados = {p.stem for p in EXTRACTIONS_DIR.glob("*.json")}
    novos = []

    for pdf in sorted(INBOX_DIR.glob("*.pdf")):
        doc_id = calcular_sha256(pdf)
        if doc_id not in ja_processados:
            novos.append({
                "doc_id": doc_id,
                "arquivo": pdf.name,
                "caminho": str(pdf),
            })

    return novos