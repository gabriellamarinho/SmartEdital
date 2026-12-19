from typing import List, Optional
from pydantic import BaseModel, Field


class Encaminhamento(BaseModel):
    acao: str
    responsavel: Optional[str] = "Não definido"
    prazo: Optional[str] = "Não definido"
    status: str = "Pendente"


class AtaResumida(BaseModel):
    titulo_reuniao: str
    data_reuniao: Optional[str] = None
    participantes: List[str] = Field(default_factory=list)
    resumo_executivo: str
    decisoes: List[str] = Field(default_factory=list)
    encaminhamentos: List[Encaminhamento] = Field(default_factory=list)