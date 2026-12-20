"""Ferramenta `verificar_elegibilidade`: cruza o edital com o perfil/respostas do estudante."""
import json
from typing import List, Optional

from app.core.extractor import ExtractionError, parse_json_response
from app.schemas.edital import EditalExtraido
from app.schemas.perfil import (
    PerfilUsuario,
    RespostaRequisito,
    ResultadoElegibilidade,
)


def verificar_elegibilidade(
    edital: EditalExtraido,
    respostas: List[RespostaRequisito],
    llm_client,
    perfil_opcional: Optional[PerfilUsuario] = None,
) -> ResultadoElegibilidade:
    contexto_perfil = (
        perfil_opcional.model_dump_json()
        if perfil_opcional
        else "Não informado"
    )
    contexto_respostas = json.dumps([r.model_dump() for r in respostas], ensure_ascii=False)

    prompt = f"""
Avalie se a pessoa atende aos requisitos do edital usando:
1) As respostas preenchidas no formulário de elegibilidade;
2) As informações opcionais do usuário (quando houver), principalmente para esclarecer itens marcados como NAO_SEI.

Não invente fatos sobre a pessoa. Se faltar informação, registre como pendência.

Responda APENAS em JSON válido:
{{
  "status": "ELEGIVEL | PARCIAL | INELEGIVEL",
  "score_aderencia": 0-100,
  "criterios_atendidos": ["..."],
  "pendencias_ou_riscos": ["..."],
  "proximos_passos": ["..."],
  "justificativa": "texto curto e objetivo"
}}

Edital: {edital.titulo} ({edital.orgao_responsavel})
Requisitos do edital: {json.dumps(edital.requisitos_elegibilidade, ensure_ascii=False)}
Respostas do formulário: {contexto_respostas}
Informações opcionais do usuário: {contexto_perfil}
"""
    try:
        dados = parse_json_response(llm_client.chat(prompt))
        return ResultadoElegibilidade.model_validate(dados)
    except ValueError as e:  # JSON inválido ou fora do esquema (ValidationError herda de ValueError)
        raise ExtractionError(f"O modelo não devolveu uma avaliação válida: {str(e)[:200]}") from e
