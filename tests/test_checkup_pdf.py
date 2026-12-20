from app.schemas.checkup import CheckupDocumentos, ItemChecklist
from app.tools.tools.checkup_pdf import gerar_pdf_checklist


def test_exporta_pdf_com_todos_os_status_do_checklist():
    status_validos = (
        "PENDENTE",
        "TENHO",
        "PROVIDENCIANDO",
        "NAO_SE_APLICA",
        "ENVIADO",
        "VALIDADO",
        "INCONSISTENTE",
    )
    checklist = CheckupDocumentos(
        doc_id="edital-123",
        titulo_edital="Edital de teste",
        itens=[
            ItemChecklist(id=str(indice), nome_documento="Documento", status=status)
            for indice, status in enumerate(status_validos)
        ],
    )

    pdf = gerar_pdf_checklist(checklist)

    assert pdf.startswith(b"%PDF")
