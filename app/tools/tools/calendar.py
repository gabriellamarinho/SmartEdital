"""Ferramenta `criar_lembrete`: gera um arquivo .ics (só com confirmação humana)."""
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from app.schemas.checkup import LembreteRequest


def _fmt_ics(dt: datetime) -> str:
    return dt.strftime("%Y%m%dT%H%M%S")


def _escapar(texto: str) -> str:
    """Escapa texto conforme RFC 5545 (\\, ;, , e quebras de linha)."""
    return (
        texto.replace("\\", "\\\\")
        .replace(";", "\\;")
        .replace(",", "\\,")
        .replace("\r\n", "\\n")
        .replace("\n", "\\n")
    )


def _dobrar(linha: str, limite: int = 74) -> str:
    """Quebra linhas longas (RFC 5545: máx. 75 octetos), contando bytes UTF-8."""
    if len(linha.encode("utf-8")) <= limite:
        return linha
    partes, atual = [], ""
    for ch in linha:
        if len((atual + ch).encode("utf-8")) > limite:
            partes.append(atual)
            atual, limite = ch, 73  # linhas de continuação começam com um espaço
        else:
            atual += ch
    partes.append(atual)
    return "\r\n ".join(partes)


def validar_periodo(req: LembreteRequest) -> tuple[datetime, datetime]:
    try:
        inicio = datetime.fromisoformat(req.data_inicio)
        fim = datetime.fromisoformat(req.data_fim) if req.data_fim else inicio + timedelta(hours=1)
    except ValueError as e:
        raise ValueError("Data inválida. Use o formato YYYY-MM-DDTHH:MM.") from e
    if fim <= inicio:
        raise ValueError("A data de fim deve ser posterior à de início.")
    return inicio, fim


def gerar_conteudo_ics(req: LembreteRequest) -> str:
    if not req.confirmado:
        raise ValueError("Confirmação humana obrigatória antes de gerar o .ics.")

    inicio, fim = validar_periodo(req)
    agora = _fmt_ics(datetime.now(timezone.utc)) + "Z"

    linhas = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//SmartEdital//Lembretes//PT-BR",
        "CALSCALE:GREGORIAN",
        "BEGIN:VEVENT",
        f"UID:{uuid4()}@smartedital",
        f"DTSTAMP:{agora}",
        f"DTSTART:{_fmt_ics(inicio)}",
        f"DTEND:{_fmt_ics(fim)}",
        f"SUMMARY:{_escapar(req.titulo)}",
        f"DESCRIPTION:{_escapar(req.descricao)}",
    ]
    if req.local:
        linhas.append(f"LOCATION:{_escapar(req.local)}")
    if req.alarme_minutos_antes:
        linhas += [
            "BEGIN:VALARM",
            "ACTION:DISPLAY",
            f"DESCRIPTION:{_escapar(req.titulo)}",
            f"TRIGGER:-PT{int(req.alarme_minutos_antes)}M",
            "END:VALARM",
        ]
    linhas += ["END:VEVENT", "END:VCALENDAR"]
    return "\r\n".join(_dobrar(l) for l in linhas) + "\r\n"
