"""Ferramenta `resumir_ata`: decisões, encaminhamentos e responsáveis."""
from app.core.extractor import ExtractionError, parse_json_response
from app.schemas.ata import AtaResumida

ATA_MAX_CHARS = 60_000


def resumir_ata(texto_ata: str, llm_client) -> AtaResumida:
    prompt = f"""
Você é um assistente especialista em atas de reunião.
Use SOMENTE o conteúdo da ata. Se responsável ou prazo não constarem, use "Não definido".
Extraia APENAS um JSON válido com:
{{
  "titulo_reuniao": "...",
  "data_reuniao": "YYYY-MM-DD ou null",
  "participantes": ["..."],
  "resumo_executivo": "...",
  "decisoes": ["..."],
  "encaminhamentos": [
    {{"acao": "...", "responsavel": "...", "prazo": "...", "status": "Pendente"}}
  ]
}}

Ata:
{texto_ata[:ATA_MAX_CHARS]}
"""
    try:
        dados = parse_json_response(llm_client.chat(prompt))
        return AtaResumida.model_validate(dados)
    except ValueError as e:
        raise ExtractionError(f"O modelo não devolveu um resumo válido: {str(e)[:200]}") from e
