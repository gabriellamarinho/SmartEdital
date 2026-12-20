import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import atas, checkup, editais, elegibilidade, lembretes, perfil, rag
from app.core.extractor import ExtractionError
from app.core.llmClient import LLMError

log = logging.getLogger("smartedital")

app = FastAPI(title="SmartEdital API")


@app.exception_handler(LLMError)
async def handle_llm_error(_: Request, error: LLMError):
    log.error("LLMError: %s", error)
    return JSONResponse(status_code=error.http_status, content={"detail": str(error)})


@app.exception_handler(ExtractionError)
async def handle_extraction_error(_: Request, error: ExtractionError):
    return JSONResponse(status_code=422, content={"detail": str(error)})


@app.middleware("http")
async def handle_unexpected_error(request: Request, call_next):
    try:
        return await call_next(request)
    except Exception:
        log.exception("Erro inesperado em %s %s", request.method, request.url.path)
        return JSONResponse(
            status_code=500,
            content={"detail": "Erro interno inesperado. Consulte os logs do backend."},
        )


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(elegibilidade.router)
app.include_router(editais.router)
app.include_router(atas.router)
app.include_router(checkup.router)
app.include_router(lembretes.router)
app.include_router(perfil.router)
app.include_router(rag.router)


@app.get("/")
def health():
    return {"status": "ok", "service": "SmartEdital API"}
