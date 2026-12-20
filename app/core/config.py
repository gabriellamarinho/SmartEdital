import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BASE_DIR / ".env")


def _str(name: str, default: str = "") -> str:
    return os.getenv(name, default).strip().strip("\"'").strip()


def _bool(name: str, default: bool) -> bool:
    return os.getenv(name, str(default)).strip().lower() in ("1", "true", "yes", "sim")


class Settings:
    PROJECT_NAME: str = "SMART EDITAL"

    # ---------- Armazenamento ----------
    UPLOAD_DIR: str = str(BASE_DIR / os.getenv("UPLOAD_DIR", "data/uploads"))
    CHROMA_DIR: str = str(BASE_DIR / os.getenv("CHROMA_DIR", "data/chroma"))
    EXTRACTION_DIR: str = str(BASE_DIR / os.getenv("EXTRACTION_DIR", "data/extractions"))
    INBOX_DIR: str = str(BASE_DIR / os.getenv("INBOX_DIR", "data/inbox_editais"))  # pasta monitorada
    CHECKUP_DIR: str = str(BASE_DIR / os.getenv("CHECKUP_DIR", "data/docs_usuario"))  # docs do estudante
    PERFIL_PATH: str = str(BASE_DIR / os.getenv("PERFIL_PATH", "data/perfil_usuario.json"))

    # ---------- LLM ----------NVIDIA 
    LLM_PROVIDER: str = _str("LLM_PROVIDER", "nvidia").lower()

    NVIDIA_API_KEY: str = _str("NVIDIA_API_KEY")
    NVIDIA_BASE_URL: str = (
        _str("NVIDIA_BASE_URL", "https://integrate.api.nvidia.com/v1")
        .rstrip("/")
        .removesuffix("/chat/completions")
    )
    NVIDIA_MODEL: str = _str("NVIDIA_MODEL", "nvidia/nemotron-3.5-lightning-30b-a3b")

    LLM_ENABLE_THINKING: bool = _bool("LLM_ENABLE_THINKING", False)

    HF_TOKEN: str = os.getenv("HF_TOKEN", "")
    HF_BASE_URL: str = os.getenv("HF_BASE_URL", "https://router.huggingface.co/v1")
    HF_MODEL: str = os.getenv("HF_MODEL", "meta-llama/Llama-3.1-8B-Instruct")

    OLLAMA_BASE_URL: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    OLLAMA_MODEL: str = os.getenv("OLLAMA_MODEL", "llama3.1")

    LLM_TIMEOUT: float = float(os.getenv("LLM_TIMEOUT", "120"))
    LLM_MAX_RETRIES: int = int(os.getenv("LLM_MAX_RETRIES", "2"))

    # ---------- RAG ----------
    EMBEDDING_MODEL: str = os.getenv("EMBEDDING_MODEL", "intfloat/multilingual-e5-small")
    CHUNK_SIZE: int = int(os.getenv("CHUNK_SIZE", "1000"))# numero de tokens por chunk
    CHUNK_OVERLAP: int = int(os.getenv("CHUNK_OVERLAP", "150")) # numero de tokens sobrepostos()
    TOP_K: int = int(os.getenv("TOP_K", "5")) # numero de chunks retornados na busca
    EXTRACT_K: int = int(os.getenv("EXTRACT_K", "3"))  # chunks por pergunta na extração
    MAX_CONTEXT_CHARS: int = int(os.getenv("MAX_CONTEXT_CHARS", "24000")) # numero maximo de caracteres do contexto
    HISTORY_TURNS: int = int(os.getenv("HISTORY_TURNS", "4")) #retorno  na memoria


settings = Settings()

for _d in (
    settings.UPLOAD_DIR,
    settings.CHROMA_DIR,
    settings.EXTRACTION_DIR,
    settings.INBOX_DIR,
    settings.CHECKUP_DIR,
):
    os.makedirs(_d, exist_ok=True)
