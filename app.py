"""El Restaurante de Mamá — aplicación Flask (frontend + API de vistas)."""

import os
from datetime import date, datetime

from flask import Flask, render_template, url_for

from config import Config
from database.db import probar_conexion
from routes.admin_routes import admin_bp
from routes.auth_routes import auth_bp
from routes.cliente_routes import cliente_bp
from routes.public_routes import public_bp
from routes.reporte_routes import reporte_bp
from utils.decorators import usuario_actual
from utils.uploads import IMAGEN_POR_DEFECTO


def crear_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    os.makedirs(Config.UPLOAD_FOLDER, exist_ok=True)

    app.register_blueprint(public_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(cliente_bp)
    app.register_blueprint(reporte_bp)

    # Global de Jinja para que también esté disponible dentro de los macros.
    app.jinja_env.globals["imagen_url"] = imagen_url

    @app.context_processor
    def inyectar_globales():
        return {
            "usuario": usuario_actual(),
            "hoy": date.today().isoformat(),
            "anio": datetime.now().year,
        }

    @app.template_filter("dinero")
    def filtro_dinero(valor):
        return f"$ {float(valor or 0):,.2f}"

    @app.template_filter("hora_corta")
    def filtro_hora(valor):
        return str(valor)[:5] if valor else ""

    @app.template_filter("fecha_larga")
    def filtro_fecha(valor):
        if not valor:
            return ""
        if isinstance(valor, str):
            return valor
        return valor.strftime("%d/%m/%Y")

    @app.errorhandler(404)
    def no_encontrado(_error):
        return render_template("errors/404.html"), 404

    @app.errorhandler(413)
    def archivo_grande(_error):
        return render_template("errors/413.html"), 413

    @app.errorhandler(500)
    def error_interno(_error):
        return render_template("errors/500.html"), 500

    return app


def imagen_url(ruta_relativa):
    """URL de la imagen de un plato, con placeholder cuando no tiene."""
    return url_for("static", filename=ruta_relativa or IMAGEN_POR_DEFECTO)


app = crear_app()


if __name__ == "__main__":
    if not probar_conexion():
        print(
            "ADVERTENCIA: no se pudo conectar a MySQL. "
            "Revisa el archivo .env y que el servidor esté encendido."
        )
    app.run(
        host="0.0.0.0",
        port=int(os.getenv("PORT", "5000")),
        debug=os.getenv("FLASK_DEBUG", "1") == "1",
    )
