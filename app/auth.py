from flask import Blueprint, current_app, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash

bp = Blueprint("auth", __name__)

ROTAS_PUBLICAS = {"auth.login", "static"}


@bp.before_app_request
def exigir_login():
    if request.endpoint in ROTAS_PUBLICAS or session.get("logado"):
        return None
    return redirect(url_for("auth.login", next=request.path))


@bp.route("/login", methods=["GET", "POST"])
def login():
    senha_hash = current_app.config.get("SENHA_HASH")
    if request.method == "POST":
        senha = request.form.get("senha", "")
        if not senha_hash:
            flash("Senha não configurada no servidor (variável OFICINA_SENHA_HASH).")
        elif check_password_hash(senha_hash, senha):
            session.clear()
            session["logado"] = True
            destino = request.args.get("next", "")
            # Só aceita caminhos internos, para evitar redirecionamento para outro site
            if not destino.startswith("/") or destino.startswith("//"):
                destino = url_for("oficina.painel")
            return redirect(destino)
        else:
            flash("Senha incorreta.")
    return render_template("login.html")


@bp.route("/sair")
def sair():
    session.clear()
    return redirect(url_for("auth.login"))
