"""Área del cliente: sus citas, su perfil y el catálogo para pre-ordenar."""

from flask import (
    Blueprint,
    flash,
    redirect,
    render_template,
    request,
    send_file,
    session,
    url_for,
)

from models import (
    categoria_model,
    mesa_model,
    plato_model,
    reserva_model,
    usuario_model,
)
from utils.decorators import cliente_requerido
from utils.pdf import comprobante_reserva
from utils.validators import (
    email_valido,
    leer_items_pedido,
    limpiar,
    parse_entero,
    password_valida,
    validar_datos_reserva,
)

cliente_bp = Blueprint("cliente", __name__, url_prefix="/cliente")

ESTADOS_EDITABLES = ("pendiente", "confirmada")


@cliente_bp.before_request
@cliente_requerido
def solo_cliente():
    return None


@cliente_bp.route("/")
def dashboard():
    reservas = reserva_model.listar_reservas(usuario_id=session["usuario_id"])
    return render_template(
        "cliente/dashboard.html",
        reservas=reservas[:5],
        total_reservas=len(reservas),
        pendientes=sum(1 for r in reservas if r["estado"] == "pendiente"),
        confirmadas=sum(1 for r in reservas if r["estado"] == "confirmada"),
        destacados=plato_model.listar_platos(solo_disponibles=True)[:3],
    )


# ----------------------------------------------------------------- reservas
@cliente_bp.route("/reservas")
def reservas():
    estado = request.args.get("estado", "")
    return render_template(
        "cliente/reservas/lista.html",
        reservas=reserva_model.listar_reservas(
            usuario_id=session["usuario_id"], estado=estado or None
        ),
        estados=reserva_model.ESTADOS,
        estado=estado,
    )


@cliente_bp.route("/reservas/nueva", methods=["GET", "POST"])
def reserva_nueva():
    if request.method == "POST":
        datos, errores = validar_datos_reserva(request.form)
        if not errores and reserva_model.hay_conflicto_horario(
            session["usuario_id"], datos["fecha"], datos["hora"]
        ):
            errores.append("Ya tienes una cita activa para esa fecha y hora.")

        if errores:
            for error in errores:
                flash(error, "danger")
        else:
            mesa_id = None
            libres = mesa_model.mesas_disponibles(
                datos["fecha"], datos["hora"], datos["personas"]
            )
            if libres:
                mesa_id = libres[0]["id"]
            reserva_id = reserva_model.crear_reserva(
                session["usuario_id"],
                datos["fecha"],
                datos["hora"],
                datos["personas"],
                notas=datos["notas"],
                mesa_id=mesa_id,
                items=leer_items_pedido(request.form),
            )
            flash(
                "Cita registrada. Queda pendiente de confirmación por el restaurante.",
                "success",
            )
            return redirect(url_for("cliente.reserva_detalle", reserva_id=reserva_id))

    return render_template(
        "cliente/reservas/form.html",
        reserva={"personas": 2},
        seleccionados={},
        platos=plato_model.listar_platos(solo_disponibles=True),
        categorias=categoria_model.listar_categorias(solo_activas=True),
        accion="Agendar",
    )


@cliente_bp.route("/reservas/<int:reserva_id>")
def reserva_detalle(reserva_id):
    reserva = reserva_model.obtener_reserva(reserva_id, usuario_id=session["usuario_id"])
    if not reserva:
        flash("Reserva no encontrada.", "danger")
        return redirect(url_for("cliente.reservas"))
    return render_template(
        "cliente/reservas/detalle.html",
        reserva=reserva,
        detalle=reserva_model.obtener_detalle(reserva_id),
        editable=reserva["estado"] in ESTADOS_EDITABLES,
    )


@cliente_bp.route("/reservas/<int:reserva_id>/editar", methods=["GET", "POST"])
def reserva_editar(reserva_id):
    reserva = reserva_model.obtener_reserva(reserva_id, usuario_id=session["usuario_id"])
    if not reserva:
        flash("Reserva no encontrada.", "danger")
        return redirect(url_for("cliente.reservas"))
    if reserva["estado"] not in ESTADOS_EDITABLES:
        flash("Solo puedes modificar citas pendientes o confirmadas.", "warning")
        return redirect(url_for("cliente.reserva_detalle", reserva_id=reserva_id))

    if request.method == "POST":
        datos, errores = validar_datos_reserva(request.form)
        if not errores and reserva_model.hay_conflicto_horario(
            session["usuario_id"], datos["fecha"], datos["hora"], excluir_reserva_id=reserva_id
        ):
            errores.append("Ya tienes otra cita activa para esa fecha y hora.")

        if errores:
            for error in errores:
                flash(error, "danger")
        else:
            libres = mesa_model.mesas_disponibles(
                datos["fecha"], datos["hora"], datos["personas"], excluir_reserva_id=reserva_id
            )
            reserva_model.actualizar_reserva(
                reserva_id,
                datos["fecha"],
                datos["hora"],
                datos["personas"],
                notas=datos["notas"],
                mesa_id=libres[0]["id"] if libres else None,
                items=leer_items_pedido(request.form),
            )
            flash("Cita actualizada.", "success")
            return redirect(url_for("cliente.reserva_detalle", reserva_id=reserva_id))

    detalle = reserva_model.obtener_detalle(reserva_id)
    return render_template(
        "cliente/reservas/form.html",
        reserva=reserva,
        seleccionados={d["plato_id"]: d["cantidad"] for d in detalle},
        platos=plato_model.listar_platos(solo_disponibles=True),
        categorias=categoria_model.listar_categorias(solo_activas=True),
        accion="Actualizar",
    )


@cliente_bp.route("/reservas/<int:reserva_id>/cancelar", methods=["POST"])
def reserva_cancelar(reserva_id):
    reserva = reserva_model.obtener_reserva(reserva_id, usuario_id=session["usuario_id"])
    if not reserva:
        flash("Reserva no encontrada.", "danger")
    elif reserva["estado"] not in ESTADOS_EDITABLES:
        flash("Esa cita ya no se puede cancelar.", "warning")
    else:
        reserva_model.cambiar_estado(reserva_id, "cancelada")
        flash("Cita cancelada.", "info")
    return redirect(url_for("cliente.reservas"))


@cliente_bp.route("/reservas/<int:reserva_id>/comprobante.pdf")
def reserva_comprobante(reserva_id):
    reserva = reserva_model.obtener_reserva(reserva_id, usuario_id=session["usuario_id"])
    if not reserva:
        flash("Reserva no encontrada.", "danger")
        return redirect(url_for("cliente.reservas"))
    buffer = comprobante_reserva(reserva, reserva_model.obtener_detalle(reserva_id))
    return send_file(
        buffer,
        mimetype="application/pdf",
        as_attachment=True,
        download_name=f"comprobante-reserva-{reserva_id}.pdf",
    )


# ------------------------------------------------------------------- perfil
@cliente_bp.route("/perfil", methods=["GET", "POST"])
def perfil():
    usuario = usuario_model.obtener_usuario(session["usuario_id"])
    if request.method == "POST":
        nombre = limpiar(request.form.get("nombre"))
        email = limpiar(request.form.get("email")).lower()
        telefono = limpiar(request.form.get("telefono")) or None
        password = request.form.get("password") or ""

        errores = []
        if len(nombre) < 3:
            errores.append("El nombre debe tener al menos 3 caracteres.")
        if not email_valido(email):
            errores.append("El correo no es válido.")
        elif not usuario_model.email_disponible(email, excluir_id=usuario["id"]):
            errores.append("Ese correo ya pertenece a otra cuenta.")
        if password and not password_valida(password):
            errores.append("La nueva contraseña debe tener al menos 6 caracteres.")

        if errores:
            for error in errores:
                flash(error, "danger")
            return render_template("cliente/perfil.html", cuenta=usuario), 400

        usuario_model.actualizar_usuario(usuario["id"], nombre, email, telefono)
        if password:
            usuario_model.cambiar_password(usuario["id"], password)
        session["usuario_nombre"] = nombre
        session["usuario_email"] = email
        flash("Perfil actualizado.", "success")
        return redirect(url_for("cliente.perfil"))

    return render_template("cliente/perfil.html", cuenta=usuario)


@cliente_bp.route("/catalogo")
def catalogo():
    categoria_id = parse_entero(request.args.get("categoria"), minimo=1)
    busqueda = limpiar(request.args.get("q"))
    return render_template(
        "cliente/catalogo.html",
        platos=plato_model.listar_platos(
            categoria_id=categoria_id, busqueda=busqueda or None, solo_disponibles=True
        ),
        categorias=categoria_model.listar_categorias(solo_activas=True),
        categoria_id=categoria_id,
        busqueda=busqueda,
    )
