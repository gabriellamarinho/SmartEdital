from app.core.extractor import Edital, parse_json_response


def test_parse_json_response_desembrulha_payload_do_edital():
    resposta = '{"edital":{"titulo":"Edital de teste","documentos_exigidos":["RG"]}}'

    dados = parse_json_response(resposta, desembrulhar=True)

    assert dados["titulo"] == "Edital de teste"
    assert dados["documentos_exigidos"] == ["RG"]


def test_edital_vazio_detecta_json_sem_dados_utilizaveis():
    assert Edital().vazio()
    assert not Edital(titulo="Seleção pública").vazio()
