import hmac

from flask import Blueprint, current_app, flash, redirect, render_template, request, session, url_for

bp = Blueprint("auth", __name__)

ROTAS_PUBLICAS = {"auth.login", "static"}


@bp.before_app_request
def exigir_login():
    if request.endpoint in ROTAS_PUBLICAS or session.get("logado"):
        return None
    return redirect(url_for("auth.login", next=request.path))


@bp.route("/login", methods=["GET", "POST"])
def login():
    senha_config = current_app.config.get("SENHA")
    if request.method == "POST":
        senha = request.form.get("senha", "")
        if not senha_config:
            flash("Senha não configurada no servidor (variável OFICINA_SENHA).")
        elif hmac.compare_digest(senha.encode(), senha_config.encode()):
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
