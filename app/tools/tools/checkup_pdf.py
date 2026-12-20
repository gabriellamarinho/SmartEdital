"""Exporta o checklist de documentos em PDF."""
from datetime import datetime
from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.schemas.checkup import CheckupDocumentos

_ROTULO = {
    "PENDENTE": "Pendente",
    "TENHO": "Já tenho",
    "PROVIDENCIANDO": "Providenciando",
    "NAO_SE_APLICA": "Não se aplica",
    "ENVIADO": "Enviado",
    "VALIDADO": "Validado",
    "INCONSISTENTE": "Inconsistente",
}
_COR = {
    "PENDENTE": "#b45309",
    "TENHO": "#047857",
    "PROVIDENCIANDO": "#b45309",
    "NAO_SE_APLICA": "#64748b",
    "ENVIADO": "#0369a1",
    "VALIDADO": "#047857",
    "INCONSISTENTE": "#be123c",
}


def gerar_pdf_checklist(checklist: CheckupDocumentos) -> bytes:
    buf = BytesIO()
    doc = SimpleDocTemplate(
        buf, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=2 * cm, bottomMargin=2 * cm,
        title=f"Checklist - {checklist.titulo_edital}", author="SmartEdital",
    )
    estilos = getSampleStyleSheet()
    titulo = ParagraphStyle("T", parent=estilos["Title"], fontSize=18, alignment=0, spaceAfter=4)
    sub = ParagraphStyle("S", parent=estilos["Normal"], fontSize=9, textColor=colors.HexColor("#64748b"))
    cel = ParagraphStyle("C", parent=estilos["Normal"], fontSize=9.5, leading=12)

    itens = checklist.itens
    validados = sum(1 for i in itens if i.status == "VALIDADO")

    flow = [
        Paragraph("Checklist de documentos", titulo),
        Paragraph(escape(checklist.titulo_edital), estilos["Heading3"]),
        Paragraph(
            f"Gerado em {datetime.now():%d/%m/%Y %H:%M} &nbsp;|&nbsp; "
            f"{validados} de {len(itens)} documentos validados",
            sub,
        ),
        Spacer(1, 14),
    ]

    if not itens:
        flow.append(Paragraph("O edital não lista documentos exigidos.", cel))
    else:
        linhas = [[Paragraph("<b>OK</b>", cel), Paragraph("<b>Documento</b>", cel),
                   Paragraph("<b>Obrig.</b>", cel), Paragraph("<b>Situação</b>", cel)]]
        for i in itens:
            nome = f"{escape(i.nome_documento)}"
            if i.arquivo_enviado or i.observacao_validacao:
                extra = []
                if i.arquivo_enviado:
                    extra.append(f"Arquivo: {escape(i.arquivo_enviado)}")
                if i.observacao_validacao:
                    extra.append(escape(i.observacao_validacao))
                nome += '<br/><font size="8" color="#64748b">' + "<br/>".join(extra) + "</font>"
            linhas.append([
                "[x]" if i.status in ("TENHO", "VALIDADO") else "[  ]",
                Paragraph(nome, cel),
                "Sim" if i.obrigatorio else "Não",
                Paragraph(f'<font color="{_COR[i.status]}"><b>{_ROTULO[i.status]}</b></font>', cel),
            ])
        tabela = Table(linhas, colWidths=[1.2 * cm, 10.3 * cm, 1.6 * cm, 3.9 * cm], repeatRows=1)
        tabela.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#eef2ff")),
            ("LINEBELOW", (0, 0), (-1, -1), 0.4, colors.HexColor("#e2e8f0")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ]))
        flow.append(tabela)

    doc.build(flow)
    return buf.getvalue()
