import re
from datetime import date
from urllib.parse import quote

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from .db import get_db

bp = Blueprint("oficina", __name__)


def normalizar_placa(placa: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", placa.upper())


@bp.app_template_filter("data_br")
def data_br(iso: str | None) -> str:
    if not iso:
        return ""
    ano, mes, dia = iso.split("-")
    return f"{dia}/{mes}/{ano}"


@bp.app_template_filter("reais")
def reais(valor: float | None) -> str:
    texto = f"{valor or 0:,.2f}"  # 1,234.56
    return "R$ " + texto.replace(",", "X").replace(".", ",").replace("X", ".")


def link_whatsapp(telefone: str, mensagem: str) -> str:
    numero = re.sub(r"\D", "", telefone)
    if not numero.startswith("55"):
        numero = "55" + numero
    return f"https://wa.me/{numero}?text={quote(mensagem)}"


@bp.route("/")
def painel():
    db = get_db()
    ordens = db.execute(
        """SELECT o.*, v.placa, v.modelo, c.nome FROM ordens o
           JOIN veiculos v ON v.id = o.veiculo_id
           JOIN clientes c ON c.id = v.cliente_id
           ORDER BY o.data DESC, o.id DESC LIMIT 10"""
    ).fetchall()
    return render_template("painel.html", ordens=ordens, lembretes=revisoes_vencidas())


@bp.route("/clientes", methods=["GET", "POST"])
def clientes():
    db = get_db()
    if request.method == "POST":
        nome = request.form.get("nome", "").strip()
        telefone = request.form.get("telefone", "").strip()
        placa = normalizar_placa(request.form.get("placa", ""))
        modelo = request.form.get("modelo", "").strip()
        ano = request.form.get("ano") or None
        if not (nome and telefone and placa and modelo):
            flash("Preencha nome, telefone, placa e modelo.")
        elif db.execute("SELECT 1 FROM veiculos WHERE placa = ?", (placa,)).fetchone():
            flash(f"A placa {placa} já está cadastrada.")
        else:
            cur = db.execute(
                "INSERT INTO clientes (nome, telefone) VALUES (?, ?)", (nome, telefone)
            )
            db.execute(
                "INSERT INTO veiculos (cliente_id, placa, modelo, ano) VALUES (?, ?, ?, ?)",
                (cur.lastrowid, placa, modelo, ano),
            )
            db.commit()
            flash("Cliente cadastrado.")
            return redirect(url_for("oficina.veiculo", placa=placa))
    lista = db.execute(
        """SELECT c.nome, c.telefone, v.placa, v.modelo FROM clientes c
           JOIN veiculos v ON v.cliente_id = c.id ORDER BY c.nome"""
    ).fetchall()
    return render_template("clientes.html", clientes=lista)


@bp.route("/buscar")
def buscar():
    placa = normalizar_placa(request.args.get("placa", ""))
    if not placa:
        return redirect(url_for("oficina.painel"))
    return redirect(url_for("oficina.veiculo", placa=placa))


@bp.route("/veiculo/<placa>")
def veiculo(placa):
    db = get_db()
    v = db.execute(
        """SELECT v.*, c.nome, c.telefone FROM veiculos v
           JOIN clientes c ON c.id = v.cliente_id WHERE v.placa = ?""",
        (normalizar_placa(placa),),
    ).fetchone()
    if v is None:
        abort(404)
    historico = db.execute(
        "SELECT * FROM ordens WHERE veiculo_id = ? ORDER BY data DESC, id DESC", (v["id"],)
    ).fetchall()
    return render_template("veiculo.html", v=v, historico=historico)


@bp.route("/veiculo/<placa>/ordem", methods=["GET", "POST"])
def nova_ordem(placa):
    db = get_db()
    v = db.execute("SELECT * FROM veiculos WHERE placa = ?", (normalizar_placa(placa),)).fetchone()
    if v is None:
        abort(404)
    if request.method == "POST":
        descricao = request.form.get("descricao", "").strip()
        if not descricao:
            flash("Descreva o serviço.")
        else:
            db.execute(
                """INSERT INTO ordens (veiculo_id, data, km, descricao, pecas, valor, status, proxima_revisao)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    v["id"],
                    request.form.get("data") or date.today().isoformat(),
                    request.form.get("km") or None,
                    descricao,
                    request.form.get("pecas", "").strip(),
                    float(request.form.get("valor") or 0),
                    request.form.get("status", "aberta"),
                    request.form.get("proxima_revisao") or None,
                ),
            )
            db.commit()
            flash("Ordem de serviço registrada.")
            return redirect(url_for("oficina.veiculo", placa=v["placa"]))
    return render_template("ordem_form.html", v=v, hoje=date.today().isoformat())


def revisoes_vencidas(hoje: str | None = None):
    """Veículos cuja última ordem tem próxima revisão já vencida."""
    hoje = hoje or date.today().isoformat()
    rows = get_db().execute(
        """SELECT v.placa, v.modelo, c.nome, c.telefone, MAX(o.proxima_revisao) AS revisao
           FROM ordens o JOIN veiculos v ON v.id = o.veiculo_id
           JOIN clientes c ON c.id = v.cliente_id
           WHERE o.proxima_revisao IS NOT NULL
           GROUP BY v.id HAVING revisao <= ? ORDER BY revisao""",
        (hoje,),
    ).fetchall()
    lembretes = []
    for r in rows:
        msg = (
            f"Olá {r['nome']}, aqui é da oficina! A revisão do seu {r['modelo']} "
            f"(placa {r['placa']}) está vencida desde {data_br(r['revisao'])}. Quer agendar?"
        )
        lembretes.append({**dict(r), "whatsapp": link_whatsapp(r["telefone"], msg)})
    return lembretes


@bp.route("/lembretes")
def lembretes():
    return render_template("lembretes.html", lembretes=revisoes_vencidas())
