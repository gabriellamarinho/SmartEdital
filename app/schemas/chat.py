from typing import List, Literal, Optional
from pydantic import BaseModel, Field


class MensagemChat(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class PerguntaRequest(BaseModel):
    pergunta: str = Field(..., min_length=1)
    historico: List[MensagemChat] = Field(default_factory=list)


class FonteResposta(BaseModel):
    pagina: Optional[int] = None
    similaridade: float
    trecho: str


class RespostaPergunta(BaseModel):
    resposta: str
    fontes: List[FonteResposta] = Field(default_factory=list)
