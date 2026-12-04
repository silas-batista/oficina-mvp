import pytest

from app import create_app


@pytest.mark.parametrize("rota", ["/", "/clientes", "/lembretes", "/veiculo/ABC1D23"])
def test_rotas_exigem_login(anonimo, rota):
    resp = anonimo.get(rota)
    assert resp.status_code == 302
    assert "/login" in resp.headers["Location"]


def test_senha_errada(anonimo):
    resp = anonimo.post("/login", data={"senha": "errada"})
    assert "Senha incorreta" in resp.get_data(as_text=True)
    assert anonimo.get("/").status_code == 302


def test_login_e_logout(anonimo):
    resp = anonimo.post("/login", data={"senha": "senha-de-teste"})
    assert resp.status_code == 302
    assert anonimo.get("/").status_code == 200
    anonimo.get("/sair")
    assert anonimo.get("/").status_code == 302


def test_redireciona_para_pagina_pedida(anonimo):
    resp = anonimo.post("/login?next=/lembretes", data={"senha": "senha-de-teste"})
    assert resp.headers["Location"].endswith("/lembretes")


def test_nao_redireciona_para_site_externo(anonimo):
    resp = anonimo.post("/login?next=//site-malicioso.com", data={"senha": "senha-de-teste"})
    assert "site-malicioso" not in resp.headers["Location"]


def test_sem_senha_configurada_ninguem_entra(tmp_path):
    app = create_app({"TESTING": True, "DATABASE": str(tmp_path / "x.sqlite"), "SENHA": None})
    c = app.test_client()
    resp = c.post("/login", data={"senha": ""})
    assert "Senha não configurada" in resp.get_data(as_text=True)
    assert c.get("/").status_code == 302


def test_senha_em_texto_vira_hash_e_some_da_config(app):
    assert app.config["SENHA"] is None
    assert app.config["SENHA_HASH"].startswith(("scrypt:", "pbkdf2:"))
    assert "senha-de-teste" not in app.config["SENHA_HASH"]


def test_login_com_hash_configurado(tmp_path):
    from werkzeug.security import generate_password_hash

    app = create_app({"TESTING": True, "DATABASE": str(tmp_path / "h.sqlite"),
                      "SENHA": None, "SENHA_HASH": generate_password_hash("s3gr3d0")})
    c = app.test_client()
    assert "Senha incorreta" in c.post("/login", data={"senha": "outra"}).get_data(as_text=True)
    assert c.post("/login", data={"senha": "s3gr3d0"}).status_code == 302
    assert c.get("/").status_code == 200
