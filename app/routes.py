import calendar
import re
from datetime import date
from urllib.parse import quote

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from .db import get_db

bp = Blueprint("oficina", __name__)

MESES_REVISAO = 6
TIPOS = {"peca": "Peça", "mao_de_obra": "Mão de obra"}


# ---------- utilitários ----------

def normalizar_placa(placa: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", (placa or "").upper())


def ler_valor(texto: str) -> float | None:
    """Aceita '140', '140,50', '1.234,56', '1.200' ou '140.50'. Retorna None se inválido."""
    texto = (texto or "").strip().replace("R$", "").strip()
    if "," in texto:
        texto = texto.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"\d{1,3}(\.\d{3})+", texto):
        # ponto como separador de milhar: '1.200' = mil e duzentos
        texto = texto.replace(".", "")
    try:
        valor = float(texto)
    except ValueError:
        return None
    return valor if valor >= 0 else None


def ler_km(texto: str) -> int | None:
    """Aceita '95000', '95.000', '95,000' ou '95 000 km'. Retorna None se não houver número."""
    digitos = re.sub(r"\D", "", texto or "")
    return int(digitos) if digitos else None


def somar_meses(iso: str, meses: int) -> str:
    d = date.fromisoformat(iso)
    mes = d.month - 1 + meses
    ano, mes = d.year + mes // 12, mes % 12 + 1
    dia = min(d.day, calendar.monthrange(ano, mes)[1])
    return date(ano, mes, dia).isoformat()


@bp.app_template_filter("data_br")
def data_br(iso: str | None) -> str:
    if not iso:
        return ""
    ano, mes, dia = iso.split("-")
    return f"{dia}/{mes}/{ano}"


@bp.app_template_filter("reais")
def reais(valor: float | None) -> str:
    texto = f"{valor or 0:,.2f}"
    return "R$ " + texto.replace(",", "X").replace(".", ",").replace("X", ".")


def link_whatsapp(telefone: str, mensagem: str) -> str:
    numero = re.sub(r"\D", "", telefone)
    if not numero.startswith("55"):
        numero = "55" + numero
    return f"https://wa.me/{numero}?text={quote(mensagem)}"


# ---------- consultas ----------

def buscar_veiculo(placa: str):
    return get_db().execute(
        """SELECT v.*, c.nome, c.telefone FROM veiculos v
           JOIN clientes c ON c.id = v.cliente_id WHERE v.placa = ?""",
        (normalizar_placa(placa),),
    ).fetchone()


def totais(ordem_id: int) -> dict:
    r = get_db().execute(
        """SELECT COALESCE(SUM(CASE WHEN tipo='peca' THEN valor END), 0) AS pecas,
                  COALESCE(SUM(CASE WHEN tipo='mao_de_obra' THEN valor END), 0) AS mao_de_obra
           FROM itens WHERE ordem_id = ?""",
        (ordem_id,),
    ).fetchone()
    return {"pecas": r["pecas"], "mao_de_obra": r["mao_de_obra"], "total": r["pecas"] + r["mao_de_obra"]}


def carregar_ordem(ordem_id: int):
    ordem = get_db().execute(
        """SELECT o.*, v.placa, v.modelo, c.nome, c.telefone FROM ordens o
           JOIN veiculos v ON v.id = o.veiculo_id JOIN clientes c ON c.id = v.cliente_id
           WHERE o.id = ?""",
        (ordem_id,),
    ).fetchone()
    if ordem is None:
        abort(404)
    return ordem


def itens_da_ordem(ordem_id: int):
    return get_db().execute("SELECT * FROM itens WHERE ordem_id = ? ORDER BY id", (ordem_id,)).fetchall()


def mensagem_orcamento(ordem, itens, t) -> str:
    carro = f"{ordem['modelo']} " if ordem["modelo"] else ""
    linhas = [f"Olá {ordem['nome']}! Orçamento do {carro}placa {ordem['placa']}:"]
    linhas += [f"- {i['descricao']}: {reais(i['valor'])}" for i in itens]
    linhas += [
        f"Peças: {reais(t['pecas'])}",
        f"Mão de obra: {reais(t['mao_de_obra'])}",
        f"Total: {reais(t['total'])}",
        "Podemos fazer?",
    ]
    return "\n".join(linhas)


def revisoes_vencidas(hoje: str | None = None):
    """Veículos cuja revisão mais recente marcada já venceu e que não estão na oficina."""
    hoje = hoje or date.today().isoformat()
    rows = get_db().execute(
        """SELECT v.placa, v.modelo, c.nome, c.telefone, MAX(o.proxima_revisao) AS revisao
           FROM ordens o JOIN veiculos v ON v.id = o.veiculo_id
           JOIN clientes c ON c.id = v.cliente_id
           WHERE o.status = 'entregue' AND o.proxima_revisao IS NOT NULL
             AND NOT EXISTS (SELECT 1 FROM ordens a WHERE a.veiculo_id = v.id AND a.status = 'aberta')
           GROUP BY v.id HAVING revisao <= ? ORDER BY revisao""",
        (hoje,),
    ).fetchall()
    lembretes = []
    for r in rows:
        carro = r["modelo"] or "carro"
        msg = (
            f"Olá {r['nome']}, aqui é da oficina! Está na hora da revisão do seu {carro} "
            f"(placa {r['placa']}), prevista para {data_br(r['revisao'])}. Quer agendar?"
        )
        lembretes.append({**dict(r), "whatsapp": link_whatsapp(r["telefone"], msg)})
    return lembretes


# ---------- telas ----------

@bp.route("/")
def painel():
    abertas = get_db().execute(
        """SELECT o.id, o.aberta_em, v.placa, v.modelo, c.nome FROM ordens o
           JOIN veiculos v ON v.id = o.veiculo_id JOIN clientes c ON c.id = v.cliente_id
           WHERE o.status = 'aberta' ORDER BY o.aberta_em, o.id"""
    ).fetchall()
    na_oficina = [{**dict(o), **totais(o["id"])} for o in abertas]
    return render_template(
        "painel.html",
        na_oficina=na_oficina,
        n_lembretes=len(revisoes_vencidas()),
        mes=resumo_do_mes(date.today().strftime("%Y-%m")),
    )


@bp.route("/buscar")
def buscar():
    placa = normalizar_placa(request.args.get("placa", ""))
    if not placa:
        return redirect(url_for("oficina.painel"))
    if buscar_veiculo(placa) is None:
        flash(f"Placa {placa} ainda não cadastrada. Abra uma ficha nova.")
        return redirect(url_for("oficina.nova_ficha", placa=placa))
    return redirect(url_for("oficina.veiculo", placa=placa))


@bp.route("/ficha/nova", methods=["GET", "POST"])
def nova_ficha():
    db = get_db()
    form = request.form if request.method == "POST" else request.args
    placa = normalizar_placa(form.get("placa", ""))
    existente = buscar_veiculo(placa) if placa else None
    # Devolve o que foi digitado se faltar algo, para não obrigar a digitar tudo de novo
    dados = {campo: form.get(campo, "").strip() for campo in ("nome", "telefone", "modelo", "km")}

    if request.method == "POST":
        nome = dados["nome"]
        telefone = dados["telefone"]
        modelo = dados["modelo"] or None
        km = ler_km(dados["km"])

        if not placa:
            flash("Informe a placa do carro.")
        elif existente is None and not (nome and telefone):
            flash("Carro novo: informe nome e telefone do cliente.")
        else:
            if existente is None:
                cur = db.execute("INSERT INTO clientes (nome, telefone) VALUES (?, ?)", (nome, telefone))
                veiculo_id = db.execute(
                    "INSERT INTO veiculos (cliente_id, placa, modelo) VALUES (?, ?, ?)",
                    (cur.lastrowid, placa, modelo),
                ).lastrowid
            else:
                veiculo_id = existente["id"]
                aberta = db.execute(
                    "SELECT id FROM ordens WHERE veiculo_id = ? AND status = 'aberta'", (veiculo_id,)
                ).fetchone()
                if aberta:
                    flash("Esse carro já está com uma ficha aberta.")
                    return redirect(url_for("oficina.ver_ordem", ordem_id=aberta["id"]))
                # Atualiza telefone/modelo se o atendente informou novos
                if telefone:
                    db.execute("UPDATE clientes SET telefone = ? WHERE id = ?", (telefone, existente["cliente_id"]))
                if modelo:
                    db.execute("UPDATE veiculos SET modelo = ? WHERE id = ?", (modelo, veiculo_id))
            ordem_id = db.execute(
                "INSERT INTO ordens (veiculo_id, aberta_em, km) VALUES (?, ?, ?)",
                (veiculo_id, date.today().isoformat(), km),
            ).lastrowid
            db.commit()
            return redirect(url_for("oficina.ver_ordem", ordem_id=ordem_id))

    return render_template("ficha_form.html", placa=placa, existente=existente, dados=dados)


@bp.route("/os/<int:ordem_id>")
def ver_ordem(ordem_id):
    ordem = carregar_ordem(ordem_id)
    itens = itens_da_ordem(ordem_id)
    t = totais(ordem_id)
    whatsapp = link_whatsapp(ordem["telefone"], mensagem_orcamento(ordem, itens, t)) if itens else None
    return render_template(
        "os.html",
        o=ordem,
        itens=itens,
        t=t,
        tipos=TIPOS,
        whatsapp=whatsapp,
        proxima_padrao=somar_meses(date.today().isoformat(), MESES_REVISAO),
    )


@bp.route("/os/<int:ordem_id>/item", methods=["POST"])
def adicionar_item(ordem_id):
    ordem = carregar_ordem(ordem_id)
    if ordem["status"] != "aberta":
        flash("Ficha já entregue: não dá pra lançar mais itens.")
        return redirect(url_for("oficina.ver_ordem", ordem_id=ordem_id))
    tipo = request.form.get("tipo", "peca")
    descricao = request.form.get("descricao", "").strip()
    valor = ler_valor(request.form.get("valor", ""))
    if tipo not in TIPOS or not descricao or valor is None:
        flash("Informe o que foi feito e um valor válido (ex.: 140,00).")
    else:
        db = get_db()
        db.execute(
            "INSERT INTO itens (ordem_id, tipo, descricao, valor) VALUES (?, ?, ?, ?)",
            (ordem_id, tipo, descricao, valor),
        )
        db.commit()
    return redirect(url_for("oficina.ver_ordem", ordem_id=ordem_id))


@bp.route("/os/<int:ordem_id>/item/<int:item_id>/remover", methods=["POST"])
def remover_item(ordem_id, item_id):
    ordem = carregar_ordem(ordem_id)
    if ordem["status"] == "aberta":
        db = get_db()
        db.execute("DELETE FROM itens WHERE id = ? AND ordem_id = ?", (item_id, ordem_id))
        db.commit()
    return redirect(url_for("oficina.ver_ordem", ordem_id=ordem_id))


@bp.route("/os/<int:ordem_id>/entregar", methods=["POST"])
def entregar(ordem_id):
    ordem = carregar_ordem(ordem_id)
    if ordem["status"] == "aberta" and not request.form.get("confirmar"):
        flash("Marque \"Conferi, pode entregar\" para confirmar a entrega.")
        return redirect(url_for("oficina.ver_ordem", ordem_id=ordem_id))
    if ordem["status"] == "aberta":
        db = get_db()
        db.execute(
            "UPDATE ordens SET status = 'entregue', entregue_em = ?, proxima_revisao = ? WHERE id = ?",
            (date.today().isoformat(), request.form.get("proxima_revisao") or None, ordem_id),
        )
        db.commit()
        flash("Carro entregue.")
    return redirect(url_for("oficina.veiculo", placa=ordem["placa"]))


@bp.route("/veiculo/<placa>")
def veiculo(placa):
    v = buscar_veiculo(placa)
    if v is None:
        abort(404)
    ordens = get_db().execute(
        "SELECT * FROM ordens WHERE veiculo_id = ? ORDER BY aberta_em DESC, id DESC", (v["id"],)
    ).fetchall()
    historico = [{**dict(o), "itens": itens_da_ordem(o["id"]), **totais(o["id"])} for o in ordens]
    return render_template("veiculo.html", v=v, historico=historico, tipos=TIPOS)


@bp.route("/lembretes")
def lembretes():
    return render_template("lembretes.html", lembretes=revisoes_vencidas())


def resumo_do_mes(mes):
    """Totais dos carros ENTREGUES no mês (AAAA-MM): peças, mão de obra e total."""
    r = get_db().execute(
        """SELECT COUNT(DISTINCT o.id) AS carros,
                  COALESCE(SUM(CASE WHEN i.tipo='peca' THEN i.valor END), 0) AS pecas,
                  COALESCE(SUM(CASE WHEN i.tipo='mao_de_obra' THEN i.valor END), 0) AS mao_de_obra
           FROM ordens o LEFT JOIN itens i ON i.ordem_id = o.id
           WHERE o.status = 'entregue' AND substr(o.entregue_em, 1, 7) = ?""",
        (mes,),
    ).fetchone()
    return {"mes": mes, "carros": r["carros"], "pecas": r["pecas"],
            "mao_de_obra": r["mao_de_obra"], "total": r["pecas"] + r["mao_de_obra"]}


@bp.route("/resumo")
def resumo():
    mes = request.args.get("mes") or date.today().strftime("%Y-%m")
    if not re.fullmatch(r"\d{4}-\d{2}", mes):
        abort(400)
    return render_template("resumo.html", **resumo_do_mes(mes))


@bp.route("/clientes")
def clientes():
    lista = get_db().execute(
        """SELECT c.nome, c.telefone, v.placa, v.modelo FROM clientes c
           JOIN veiculos v ON v.cliente_id = c.id ORDER BY c.nome"""
    ).fetchall()
    return render_template("clientes.html", clientes=lista)
