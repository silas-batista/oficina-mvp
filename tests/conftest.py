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


@pytest.fixture
def cliente_cadastrado(client):
    client.post(
        "/clientes",
        data={"nome": "João", "telefone": "(62) 99999-0000", "placa": "abc-1d23", "modelo": "Gol 1.0", "ano": "2012"},
    )
    return "ABC1D23"
