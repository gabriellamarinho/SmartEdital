import json
from app.schemas.ata import AtaResumida


def resumir_ata(texto_ata: str, llm_client) -> AtaResumida:
    prompt = f"""
Você é um assistente especialista em atas de reunião.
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
{texto_ata}
"""
    resposta_bruta = llm_client.chat(prompt)
    dados = json.loads(resposta_bruta)
    return AtaResumida.model_validate(dados)