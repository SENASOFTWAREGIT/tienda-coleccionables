"""Páginas públicas: portada y catálogo."""

from flask import Blueprint, render_template, request

from models import categoria_model, plato_model
from utils.validators import limpiar, parse_entero

public_bp = Blueprint("public", __name__)


@public_bp.route("/")
def index():
    destacados = plato_model.listar_platos(solo_disponibles=True)[:6]
    return render_template("public/index.html", destacados=destacados)


@public_bp.route("/catalogo")
def catalogo():
    categoria_id = parse_entero(request.args.get("categoria"), minimo=1)
    busqueda = limpiar(request.args.get("q"))
    platos = plato_model.listar_platos(
        categoria_id=categoria_id, busqueda=busqueda or None, solo_disponibles=True
    )
    return render_template(
        "public/catalogo.html",
        platos=platos,
        categorias=categoria_model.listar_categorias(solo_activas=True),
        categoria_id=categoria_id,
        busqueda=busqueda,
    )


@public_bp.route("/catalogo/<int:plato_id>")
def detalle_plato(plato_id):
    plato = plato_model.obtener_plato(plato_id)
    if not plato or not plato["disponible"]:
        return render_template("errors/404.html"), 404
    relacionados = [
        p
        for p in plato_model.listar_platos(
            categoria_id=plato["categoria_id"], solo_disponibles=True
        )
        if p["id"] != plato_id
    ][:3]
    return render_template(
        "public/detalle_plato.html", plato=plato, relacionados=relacionados
    )
