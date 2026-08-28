"""Módulo de reportes PDF (solo administradores)."""

from flask import Blueprint, render_template, request, send_file

from models import plato_model, reporte_model, reserva_model
from utils.decorators import admin_requerido
from utils.pdf import (
    comprobante_reserva,
    reporte_catalogo,
    reporte_clientes,
    reporte_platos_pedidos,
    reporte_reservas,
)
from utils.validators import limpiar

reporte_bp = Blueprint("reportes", __name__, url_prefix="/admin/reportes")


@reporte_bp.before_request
@admin_requerido
def solo_admin():
    return None


def _rango():
    desde = limpiar(request.args.get("desde")) or None
    hasta = limpiar(request.args.get("hasta")) or None
    return desde, hasta


def _texto_rango(desde, hasta):
    if desde and hasta:
        return f"Del {desde} al {hasta}"
    if desde:
        return f"Desde {desde}"
    if hasta:
        return f"Hasta {hasta}"
    return "Todos los registros"


def _pdf(buffer, nombre):
    return send_file(
        buffer, mimetype="application/pdf", as_attachment=True, download_name=nombre
    )


@reporte_bp.route("/")
def index():
    desde, hasta = _rango()
    return render_template(
        "admin/reportes.html",
        desde=desde or "",
        hasta=hasta or "",
        estado=request.args.get("estado", ""),
        estados=reserva_model.ESTADOS,
        resumen=reporte_model.resumen_general(),
        por_estado=reporte_model.reservas_por_estado(desde, hasta),
        por_dia=reporte_model.reservas_por_dia(desde, hasta),
        top_platos=reporte_model.platos_mas_pedidos(desde, hasta, limite=10),
        clientes=reporte_model.clientes_frecuentes(limite=10),
    )


@reporte_bp.route("/reservas.pdf")
def pdf_reservas():
    desde, hasta = _rango()
    estado = request.args.get("estado") or None
    reservas = reserva_model.listar_reservas(estado=estado, desde=desde, hasta=hasta)
    subtitulo = _texto_rango(desde, hasta)
    if estado:
        subtitulo += f" — estado: {estado}"
    buffer = reporte_reservas(
        reservas, reporte_model.reservas_por_estado(desde, hasta), subtitulo
    )
    return _pdf(buffer, "reporte-reservas.pdf")


@reporte_bp.route("/catalogo.pdf")
def pdf_catalogo():
    buffer = reporte_catalogo(plato_model.listar_platos())
    return _pdf(buffer, "reporte-catalogo.pdf")


@reporte_bp.route("/platos.pdf")
def pdf_platos():
    desde, hasta = _rango()
    buffer = reporte_platos_pedidos(
        reporte_model.platos_mas_pedidos(desde, hasta, limite=50),
        _texto_rango(desde, hasta),
    )
    return _pdf(buffer, "reporte-platos-mas-pedidos.pdf")


@reporte_bp.route("/clientes.pdf")
def pdf_clientes():
    buffer = reporte_clientes(reporte_model.clientes_frecuentes(limite=200))
    return _pdf(buffer, "reporte-clientes.pdf")


@reporte_bp.route("/reserva/<int:reserva_id>.pdf")
def pdf_reserva(reserva_id):
    reserva = reserva_model.obtener_reserva(reserva_id)
    if not reserva:
        return render_template("errors/404.html"), 404
    buffer = comprobante_reserva(reserva, reserva_model.obtener_detalle(reserva_id))
    return _pdf(buffer, f"comprobante-reserva-{reserva_id}.pdf")
