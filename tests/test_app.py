from datetime import date, timedelta
from urllib.parse import unquote

from conftest import abrir_ficha

from app.routes import data_br, ler_km, ler_valor, link_whatsapp, normalizar_placa, reais, somar_meses


# ---------- funções utilitárias ----------

def test_normalizar_placa():
    assert normalizar_placa("abc-1d23") == "ABC1D23"
    assert normalizar_placa(" xyz 9876 ") == "XYZ9876"


def test_ler_valor_formatos_brasileiros():
    assert ler_valor("140") == 140
    assert ler_valor("140,50") == 140.5
    assert ler_valor("1.234,56") == 1234.56
    assert ler_valor("R$ 80,00") == 80
    assert ler_valor("abc") is None
    assert ler_valor("-5") is None


def test_ler_valor_milhar_com_ponto():
    # "1.200" no Brasil é mil e duzentos, não R$ 1,20
    assert ler_valor("1.200") == 1200
    assert ler_valor("R$ 1.200") == 1200
    assert ler_valor("12.500") == 12500
    assert ler_valor("1.234.567") == 1234567
    # ponto com 1 ou 2 casas continua sendo decimal
    assert ler_valor("140.50") == 140.5
    assert ler_valor("12.5") == 12.5


def test_ler_km_aceita_jeito_brasileiro():
    # "95.000" no celular era salvo como 95 km
    assert ler_km("95000") == 95000
    assert ler_km("95.000") == 95000
    assert ler_km("95,000") == 95000
    assert ler_km("95 000 km") == 95000
    assert ler_km("") is None
    assert ler_km("abc") is None


def test_somar_meses():
    assert somar_meses("2026-12-02", 6) == "2027-06-02"
    assert somar_meses("2026-08-31", 6) == "2027-02-28"


def test_data_br_e_reais():
    assert data_br("2026-11-05") == "05/11/2026"
    assert data_br(None) == ""
    assert reais(1234.5) == "R$ 1.234,50"


def test_link_whatsapp_adiciona_ddi_e_codifica():
    link = link_whatsapp("(62) 99999-0000", "Olá tudo bem?")
    assert link.startswith("https://wa.me/5562999990000?text=")
    assert "Ol%C3%A1%20tudo%20bem%3F" in link


# ---------- ficha ----------

def test_carro_novo_exige_nome_e_telefone(client):
    resp = client.post("/ficha/nova", data={"placa": "XYZ9876"})
    assert "informe nome e telefone" in resp.get_data(as_text=True)


def test_tela_nova_ficha_tem_um_unico_campo_placa_sem_bloqueio_do_navegador(client):
    # Bug no celular: a barra de busca tinha outro campo "Placa"; quem digitava nele
    # e tocava em "Abrir ficha" era barrado pelo navegador (required) sem aviso visível.
    html = client.get("/ficha/nova").get_data(as_text=True)
    assert html.count('name="placa"') == 1
    assert "required" not in html
    assert 'type="number"' not in html
    assert "novalidate" in html


def test_nova_ficha_pela_busca_leva_a_placa_digitada(client):
    # "+ Nova ficha" na barra de busca envia a placa digitada (GET /ficha/nova?placa=...)
    html = client.get("/").get_data(as_text=True)
    assert 'formaction="/ficha/nova"' in html
    html = client.get("/ficha/nova?placa=tst-1a23").get_data(as_text=True)
    assert 'value="TST1A23"' in html


def test_ficha_sem_placa_avisa_e_mantem_o_que_foi_digitado(client):
    resp = client.post(
        "/ficha/nova", data={"placa": "", "nome": "Carlos Teste", "telefone": "(62) 90000-0000", "km": "95.000"}
    )
    html = resp.get_data(as_text=True)
    assert resp.status_code == 200
    assert "Informe a placa do carro." in html
    assert 'value="Carlos Teste"' in html
    assert 'value="(62) 90000-0000"' in html


def test_km_com_ponto_e_salvo_certo(client):
    ordem = abrir_ficha(client, placa="TST1A23", nome="Carlos Teste", telefone="(62) 90000-0000", km="95.000")
    assert "95000 km" in client.get(f"/os/{ordem}").get_data(as_text=True)


def test_form_de_item_valida_no_servidor(client, ficha):
    html = client.get(f"/os/{ficha}").get_data(as_text=True)
    assert "required" not in html
    resp = client.post(f"/os/{ficha}/item", data={"tipo": "peca", "descricao": "", "valor": ""}, follow_redirects=True)
    assert "Informe o que foi feito" in resp.get_data(as_text=True)


def test_ficha_aparece_no_painel(client, ficha):
    html = client.get("/").get_data(as_text=True)
    assert "Carros na oficina (1)" in html
    assert "ABC1D23" in html


def test_buscar_placa_nova_leva_para_nova_ficha(client):
    resp = client.get("/buscar?placa=zzz0000")
    assert "/ficha/nova?placa=ZZZ0000" in resp.headers["Location"]


def test_buscar_placa_existente_mostra_historico(client, ficha):
    resp = client.get("/buscar?placa=abc1d23")
    assert resp.headers["Location"].endswith("/veiculo/ABC1D23")


def test_nao_abre_duas_fichas_pro_mesmo_carro(client, ficha):
    resp = client.post("/ficha/nova", data={"placa": "ABC1D23"})
    assert resp.headers["Location"].endswith(f"/os/{ficha}")


def test_carro_que_volta_nao_precisa_recadastrar(client, ficha):
    client.post(f"/os/{ficha}/entregar", data={"proxima_revisao": "", "confirmar": "1"})
    nova = abrir_ficha(client, placa="ABC1D23")
    assert nova != ficha
    assert "João" in client.get(f"/os/{nova}").get_data(as_text=True)


# ---------- itens e totais (caso da coifa esquecida) ----------

def test_lancar_itens_e_totais_separados(client, ficha):
    client.post(f"/os/{ficha}/item", data={"tipo": "peca", "descricao": "Amortecedor", "valor": "300,00"})
    client.post(f"/os/{ficha}/item", data={"tipo": "mao_de_obra", "descricao": "Troca suspensão", "valor": "200"})
    # pedido no meio do serviço
    client.post(f"/os/{ficha}/item", data={"tipo": "peca", "descricao": "Coifa", "valor": "80,00"})
    client.post(f"/os/{ficha}/item", data={"tipo": "mao_de_obra", "descricao": "Troca coifa", "valor": "60"})
    html = client.get(f"/os/{ficha}").get_data(as_text=True)
    assert "Coifa" in html
    assert "R$ 380,00" in html  # peças
    assert "R$ 260,00" in html  # mão de obra
    assert "R$ 640,00" in html  # total


def test_valor_invalido_nao_e_lancado(client, ficha):
    resp = client.post(f"/os/{ficha}/item", data={"tipo": "peca", "descricao": "X", "valor": "abc"}, follow_redirects=True)
    assert "valor válido" in resp.get_data(as_text=True)
    assert "Nenhum item lançado" in resp.get_data(as_text=True)


def test_remover_item(client, ficha, app):
    client.post(f"/os/{ficha}/item", data={"tipo": "peca", "descricao": "Errado", "valor": "10"})
    with app.app_context():
        from app.db import get_db
        item_id = get_db().execute("SELECT id FROM itens").fetchone()["id"]
    client.post(f"/os/{ficha}/item/{item_id}/remover")
    assert "Errado" not in client.get(f"/os/{ficha}").get_data(as_text=True)


def test_orcamento_whatsapp_tem_itens_e_total(client, ficha):
    client.post(f"/os/{ficha}/item", data={"tipo": "peca", "descricao": "Pastilha", "valor": "120"})
    html = client.get(f"/os/{ficha}").get_data(as_text=True)
    assert "https://wa.me/5562999990000" in html
    texto = unquote(html.split("https://wa.me/5562999990000?text=")[1].split('"')[0])
    assert "Pastilha: R$ 120,00" in texto
    assert "Total: R$ 120,00" in texto


def test_ficha_entregue_nao_aceita_itens(client, ficha):
    client.post(f"/os/{ficha}/entregar", data={"proxima_revisao": "", "confirmar": "1"})
    resp = client.post(f"/os/{ficha}/item", data={"tipo": "peca", "descricao": "X", "valor": "1"}, follow_redirects=True)
    assert "já entregue" in resp.get_data(as_text=True)


def test_revisao_padrao_6_meses(client, ficha):
    html = client.get(f"/os/{ficha}").get_data(as_text=True)
    assert somar_meses(date.today().isoformat(), 6) in html


# ---------- histórico, lembretes, resumo ----------

def test_historico_mostra_itens(client, ficha):
    client.post(f"/os/{ficha}/item", data={"tipo": "peca", "descricao": "Óleo 5W30", "valor": "90"})
    client.post(f"/os/{ficha}/entregar", data={"proxima_revisao": "2027-06-02", "confirmar": "1"})
    html = client.get("/veiculo/ABC1D23").get_data(as_text=True)
    assert "Óleo 5W30" in html and "02/06/2027" in html


def test_lembrete_de_revisao_vencida(client, ficha):
    ontem = (date.today() - timedelta(days=1)).isoformat()
    client.post(f"/os/{ficha}/entregar", data={"proxima_revisao": ontem, "confirmar": "1"})
    html = client.get("/lembretes").get_data(as_text=True)
    assert "João" in html
    assert "https://wa.me/5562999990000" in html


def test_revisao_futura_nao_gera_lembrete(client, ficha):
    futuro = (date.today() + timedelta(days=30)).isoformat()
    client.post(f"/os/{ficha}/entregar", data={"proxima_revisao": futuro, "confirmar": "1"})
    assert "Nenhuma revisão vencida" in client.get("/lembretes").get_data(as_text=True)


def test_carro_na_oficina_nao_gera_lembrete(client, ficha):
    ontem = (date.today() - timedelta(days=1)).isoformat()
    client.post(f"/os/{ficha}/entregar", data={"proxima_revisao": ontem, "confirmar": "1"})
    abrir_ficha(client, placa="ABC1D23")  # cliente voltou
    assert "Nenhuma revisão vencida" in client.get("/lembretes").get_data(as_text=True)


def test_resumo_do_mes_separa_pecas_e_mao_de_obra(client, ficha):
    client.post(f"/os/{ficha}/item", data={"tipo": "peca", "descricao": "Filtro", "valor": "50"})
    client.post(f"/os/{ficha}/item", data={"tipo": "mao_de_obra", "descricao": "Troca", "valor": "70"})
    client.post(f"/os/{ficha}/entregar", data={"proxima_revisao": "", "confirmar": "1"})
    html = client.get("/resumo").get_data(as_text=True)
    assert "R$ 70,00" in html and "R$ 50,00" in html and "R$ 120,00" in html


def test_resumo_ignora_carros_ainda_na_oficina(client, ficha):
    client.post(f"/os/{ficha}/item", data={"tipo": "peca", "descricao": "Filtro", "valor": "50"})
    assert "R$ 50,00" not in client.get("/resumo").get_data(as_text=True)


# ---------- ajustes de legibilidade ----------

def test_botao_whatsapp_fica_logo_abaixo_dos_totais(client, ficha):
    client.post(f"/os/{ficha}/item", data={"tipo": "peca", "descricao": "Pastilha", "valor": "120"})
    html = client.get(f"/os/{ficha}").get_data(as_text=True)
    assert html.index('id="enviar-orcamento"') < html.index("Lançar item")


def test_ficha_entregue_nao_mostra_botao_de_orcamento(client, ficha):
    client.post(f"/os/{ficha}/item", data={"tipo": "peca", "descricao": "Pastilha", "valor": "120"})
    client.post(f"/os/{ficha}/entregar", data={"proxima_revisao": "", "confirmar": "1"})
    assert 'id="enviar-orcamento"' not in client.get(f"/os/{ficha}").get_data(as_text=True)


def test_painel_mostra_mao_de_obra_do_mes(client, ficha):
    client.post(f"/os/{ficha}/item", data={"tipo": "peca", "descricao": "Filtro", "valor": "50"})
    client.post(f"/os/{ficha}/item", data={"tipo": "mao_de_obra", "descricao": "Troca", "valor": "70"})
    client.post(f"/os/{ficha}/entregar", data={"proxima_revisao": "", "confirmar": "1"})
    html = client.get("/").get_data(as_text=True)
    secao = html.split('class="mes"')[1].split("</section>")[0]
    assert "Mão de obra" in secao and "R$ 70,00" in secao and "R$ 120,00" in secao


def test_entrega_exige_confirmacao(client, ficha):
    resp = client.post(f"/os/{ficha}/entregar", data={"proxima_revisao": ""}, follow_redirects=True)
    html = resp.get_data(as_text=True)
    assert "Conferi, pode entregar" in html
    assert "NA OFICINA" in html


def test_entrega_com_confirmacao_muda_status(client, ficha):
    client.post(f"/os/{ficha}/entregar", data={"proxima_revisao": "", "confirmar": "1"})
    resp = client.get(f"/os/{ficha}")
    assert "ENTREGUE em" in resp.get_data(as_text=True)
