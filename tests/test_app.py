from datetime import date, timedelta

from app.routes import data_br, link_whatsapp, normalizar_placa, reais


def test_data_br():
    assert data_br("2026-11-05") == "05/11/2026"
    assert data_br(None) == ""


def test_reais():
    assert reais(1234.5) == "R$ 1.234,50"
    assert reais(None) == "R$ 0,00"


def test_normalizar_placa():
    assert normalizar_placa("abc-1d23") == "ABC1D23"
    assert normalizar_placa(" xyz 9876 ") == "XYZ9876"


def test_link_whatsapp_adiciona_ddi_e_codifica():
    link = link_whatsapp("(62) 99999-0000", "Olá tudo bem?")
    assert link.startswith("https://wa.me/5562999990000?text=")
    assert "Ol%C3%A1%20tudo%20bem%3F" in link


def test_painel_abre_vazio(client):
    resp = client.get("/")
    assert resp.status_code == 200
    assert "Nenhum serviço registrado" in resp.get_data(as_text=True)


def test_cadastrar_cliente_redireciona_para_veiculo(client):
    resp = client.post(
        "/clientes",
        data={"nome": "Maria", "telefone": "62988887777", "placa": "XYZ9876", "modelo": "Uno"},
        follow_redirects=True,
    )
    html = resp.get_data(as_text=True)
    assert "XYZ9876" in html and "Maria" in html


def test_cadastro_exige_campos(client):
    resp = client.post("/clientes", data={"nome": "", "telefone": "", "placa": "", "modelo": ""})
    assert "Preencha nome" in resp.get_data(as_text=True)


def test_placa_duplicada_bloqueada(client, cliente_cadastrado):
    resp = client.post(
        "/clientes",
        data={"nome": "Outro", "telefone": "1", "placa": cliente_cadastrado, "modelo": "X"},
    )
    assert "já está cadastrada" in resp.get_data(as_text=True)


def test_registrar_ordem_aparece_no_historico(client, cliente_cadastrado):
    client.post(
        f"/veiculo/{cliente_cadastrado}/ordem",
        data={"descricao": "Troca de óleo", "valor": "150", "km": "80000"},
    )
    html = client.get(f"/veiculo/{cliente_cadastrado}").get_data(as_text=True)
    assert "Troca de óleo" in html
    assert "R$ 150,00" in html


def test_buscar_placa_inexistente_da_404(client):
    resp = client.get("/buscar?placa=zzz0000", follow_redirects=True)
    assert resp.status_code == 404


def test_lembrete_de_revisao_vencida(client, cliente_cadastrado):
    ontem = (date.today() - timedelta(days=1)).isoformat()
    client.post(
        f"/veiculo/{cliente_cadastrado}/ordem",
        data={"descricao": "Revisão", "valor": "0", "proxima_revisao": ontem},
    )
    html = client.get("/lembretes").get_data(as_text=True)
    assert "João" in html
    assert "https://wa.me/5562999990000" in html


def test_revisao_futura_nao_gera_lembrete(client, cliente_cadastrado):
    futuro = (date.today() + timedelta(days=30)).isoformat()
    client.post(
        f"/veiculo/{cliente_cadastrado}/ordem",
        data={"descricao": "Revisão", "valor": "0", "proxima_revisao": futuro},
    )
    assert "Nenhuma revisão vencida" in client.get("/lembretes").get_data(as_text=True)
