from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api import atas, checkup, editais, lembretes

app = FastAPI(title="SmartEdital API")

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

app.include_router(editais.router)
app.include_router(atas.router)
app.include_router(checkup.router)
app.include_router(lembretes.router)


@app.get("/")
def health():
    return {"status": "ok", "service": "SmartEdital API"}
