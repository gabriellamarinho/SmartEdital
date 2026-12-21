from typing import Any, Dict, List, Literal, Optional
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


class AgentTurnRequest(BaseModel):
    pergunta: str = Field(..., min_length=1, max_length=2000)
    historico: List[MensagemChat] = Field(default_factory=list)


class AgentTraceStep(BaseModel):
    iteration: int
    tool: str
    arguments: Any
    result: str
    step: int


class AgentTurnResponse(BaseModel):
    answer: str
    trace: List[AgentTraceStep]
    iterations: int
    pending_reminder: Optional[Dict[str, Any]] = None
