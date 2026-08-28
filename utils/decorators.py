"""Control de acceso por sesión y por rol."""

from functools import wraps

from flask import flash, redirect, session, url_for


def usuario_actual():
    if "usuario_id" not in session:
        return None
    return {
        "id": session["usuario_id"],
        "nombre": session.get("usuario_nombre"),
        "email": session.get("usuario_email"),
        "rol": session.get("usuario_rol"),
    }


def login_requerido(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        if "usuario_id" not in session:
            flash("Debes iniciar sesión para continuar.", "warning")
            return redirect(url_for("auth.login"))
        return func(*args, **kwargs)

    return wrapper


def rol_requerido(*roles):
    def decorador(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            if "usuario_id" not in session:
                flash("Debes iniciar sesión para continuar.", "warning")
                return redirect(url_for("auth.login"))
            if session.get("usuario_rol") not in roles:
                flash("No tienes permisos para acceder a esa sección.", "danger")
                return redirect(url_for("auth.destino_por_rol"))
            return func(*args, **kwargs)

        return wrapper

    return decorador


admin_requerido = rol_requerido("admin")
cliente_requerido = rol_requerido("cliente")
