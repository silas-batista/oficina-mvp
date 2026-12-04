import os
from pathlib import Path

from flask import Flask
from werkzeug.security import generate_password_hash


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY", "dev"),
        DATABASE=str(Path(app.instance_path) / "oficina.sqlite"),
        # Acesso da oficina: preferir OFICINA_SENHA_HASH (gerado com gerar_hash_senha.py).
        # OFICINA_SENHA (texto) ainda é aceita por compatibilidade, mas vira hash na inicialização.
        SENHA_HASH=os.environ.get("OFICINA_SENHA_HASH"),
        SENHA=os.environ.get("OFICINA_SENHA"),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.environ.get("RENDER") is not None,  # HTTPS no deploy
    )
    if test_config:
        app.config.update(test_config)

    # Nunca manter a senha em texto na memória da aplicação: só o hash (scrypt, com salt)
    if not app.config.get("SENHA_HASH") and app.config.get("SENHA"):
        app.config["SENHA_HASH"] = generate_password_hash(app.config["SENHA"])
    app.config["SENHA"] = None

    Path(app.instance_path).mkdir(parents=True, exist_ok=True)

    from . import auth, db, routes

    db.init_app(app)
    app.register_blueprint(auth.bp)
    app.register_blueprint(routes.bp)

    # Cria as tabelas na primeira execução (útil no deploy)
    if not Path(app.config["DATABASE"]).exists():
        with app.app_context():
            db.init_db()

    return app
