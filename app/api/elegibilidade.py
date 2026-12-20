from datetime import datetime, timedelta
from uuid import uuid4
from app.schemas.checkup import LembreteRequest


def _fmt_ics(dt: datetime) -> str:
    return dt.strftime("%Y%m%dT%H%M%S")


def gerar_conteudo_ics(req: LembreteRequest) -> str:
    if not req.confirmado:
        raise ValueError("Confirmação humana obrigatória antes de gerar o .ics.")

    inicio = datetime.fromisoformat(req.data_inicio)
    fim = datetime.fromisoformat(req.data_fim) if req.data_fim else inicio + timedelta(hours=1)
    agora = _fmt_ics(datetime.utcnow()) + "Z"

    linhas = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//SmartEdital//Lembretes//PT-BR",
        "BEGIN:VEVENT",
        f"UID:{uuid4()}@smartedital",
        f"DTSTAMP:{agora}",
        f"DTSTART:{_fmt_ics(inicio)}",
        f"DTEND:{_fmt_ics(fim)}",
        f"SUMMARY:{req.titulo}",
        f"DESCRIPTION:{req.descricao.replace(chr(10), '\\n')}",
        f"LOCATION:{req.local or ''}",
        "END:VEVENT",
        "END:VCALENDAR",
    ]
    return "\r\n".join(linhas) + "\r\n"