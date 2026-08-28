"""Login, registro y cierre de sesión."""

from flask import (
    Blueprint,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from models import usuario_model
from utils.validators import email_valido, limpiar, password_valida

auth_bp = Blueprint("auth", __name__)


def _iniciar_sesion(usuario):
    session.clear()
    session["usuario_id"] = usuario["id"]
    session["usuario_nombre"] = usuario["nombre"]
    session["usuario_email"] = usuario["email"]
    session["usuario_rol"] = usuario["rol"]


@auth_bp.route("/destino")
def destino_por_rol():
    rol = session.get("usuario_rol")
    if rol == "admin":
        return redirect(url_for("admin.dashboard"))
    if rol == "cliente":
        return redirect(url_for("cliente.dashboard"))
    return redirect(url_for("public.index"))


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if "usuario_id" in session:
        return redirect(url_for("auth.destino_por_rol"))

    if request.method == "POST":
        email = limpiar(request.form.get("email")).lower()
        password = request.form.get("password") or ""
        usuario = usuario_model.verificar_credenciales(email, password)
        if usuario:
            _iniciar_sesion(usuario)
            flash(f"Bienvenido, {usuario['nombre']}.", "success")
            return redirect(url_for("auth.destino_por_rol"))
        flash("Correo o contraseña incorrectos.", "danger")
        return render_template("auth/login.html", email=email), 401

    return render_template("auth/login.html", email="")


@auth_bp.route("/registro", methods=["GET", "POST"])
def registro():
    if "usuario_id" in session:
        return redirect(url_for("auth.destino_por_rol"))

    datos = {"nombre": "", "email": "", "telefono": ""}
    if request.method == "POST":
        datos = {
            "nombre": limpiar(request.form.get("nombre")),
            "email": limpiar(request.form.get("email")).lower(),
            "telefono": limpiar(request.form.get("telefono")),
        }
        password = request.form.get("password") or ""
        confirmar = request.form.get("confirmar") or ""

        errores = []
        if len(datos["nombre"]) < 3:
            errores.append("El nombre debe tener al menos 3 caracteres.")
        if not email_valido(datos["email"]):
            errores.append("Ingresa un correo electrónico válido.")
        elif not usuario_model.email_disponible(datos["email"]):
            errores.append("Ese correo ya está registrado.")
        if not password_valida(password):
            errores.append("La contraseña debe tener al menos 6 caracteres.")
        elif password != confirmar:
            errores.append("Las contraseñas no coinciden.")

        if errores:
            for error in errores:
                flash(error, "danger")
            return render_template("auth/registro.html", **datos), 400

        # El autoregistro siempre crea clientes; los admins los crea otro admin.
        usuario_id = usuario_model.crear_usuario(
            datos["nombre"],
            datos["email"],
            password,
            telefono=datos["telefono"] or None,
            rol="cliente",
        )
        _iniciar_sesion(
            {
                "id": usuario_id,
                "nombre": datos["nombre"],
                "email": datos["email"],
                "rol": "cliente",
            }
        )
        flash("Cuenta creada. ¡Bienvenido!", "success")
        return redirect(url_for("cliente.dashboard"))

    return render_template("auth/registro.html", **datos)


@auth_bp.route("/logout")
def logout():
    session.clear()
    flash("Sesión cerrada correctamente.", "info")
    return redirect(url_for("public.index"))
