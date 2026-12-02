import re

import pytest

from app import create_app

SENHA_TESTE = "senha-de-teste"


@pytest.fixture
def app(tmp_path):
    app = create_app(
        {"TESTING": True, "DATABASE": str(tmp_path / "test.sqlite"), "SENHA": SENHA_TESTE}
    )
    yield app


@pytest.fixture
def anonimo(app):
    """Cliente HTTP sem login."""
    return app.test_client()


@pytest.fixture
def client(app):
    """Cliente HTTP já logado."""
    c = app.test_client()
    c.post("/login", data={"senha": SENHA_TESTE})
    return c


def abrir_ficha(client, **dados) -> int:
    """Abre uma ficha e devolve o id da ordem."""
    resp = client.post("/ficha/nova", data=dados)
    assert resp.status_code == 302, resp.get_data(as_text=True)
    return int(re.search(r"/os/(\d+)", resp.headers["Location"]).group(1))


@pytest.fixture
def ficha(client):
    """Carro novo (Corsa ABC1D23 do João) com ficha aberta."""
    return abrir_ficha(
        client, placa="abc-1d23", nome="João", telefone="(62) 99999-0000", modelo="Corsa", km="80000"
    )
