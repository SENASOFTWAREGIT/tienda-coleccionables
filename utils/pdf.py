"""Generación de los reportes PDF del panel de administración (ReportLab)."""

import os
from datetime import datetime
from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Image,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from config import BASE_DIR

COLOR_PRIMARIO = colors.HexColor("#b5411f")
COLOR_SUAVE = colors.HexColor("#fdf2e9")

_estilos = getSampleStyleSheet()
ESTILO_TITULO = ParagraphStyle(
    "TituloReporte",
    parent=_estilos["Title"],
    fontSize=18,
    textColor=COLOR_PRIMARIO,
    spaceAfter=2,
)
ESTILO_SUBTITULO = ParagraphStyle(
    "SubtituloReporte",
    parent=_estilos["Normal"],
    fontSize=9.5,
    alignment=TA_CENTER,
    textColor=colors.HexColor("#6c757d"),
)
ESTILO_CELDA = ParagraphStyle(
    "Celda", parent=_estilos["Normal"], fontSize=8.5, leading=11
)
ESTILO_SECCION = ParagraphStyle(
    "Seccion",
    parent=_estilos["Heading3"],
    fontSize=12,
    textColor=COLOR_PRIMARIO,
    spaceBefore=10,
    spaceAfter=4,
)


def _pie_de_pagina(canvas, documento):
    canvas.saveState()
    canvas.setFont("Helvetica", 7.5)
    canvas.setFillColor(colors.HexColor("#8a8a8a"))
    canvas.drawString(
        15 * mm, 10 * mm, "El Restaurante de Mamá — Sistema de citas"
    )
    canvas.drawRightString(
        documento.pagesize[0] - 15 * mm, 10 * mm, f"Página {canvas.getPageNumber()}"
    )
    canvas.restoreState()


def _tabla(encabezados, filas, anchos=None, alineacion_derecha=()):
    datos = [[Paragraph(f"<b>{h}</b>", ESTILO_CELDA) for h in encabezados]]
    for fila in filas:
        datos.append([Paragraph(str(celda), ESTILO_CELDA) for celda in fila])

    tabla = Table(datos, colWidths=anchos, repeatRows=1, hAlign="LEFT")
    estilo = [
        ("BACKGROUND", (0, 0), (-1, 0), COLOR_PRIMARIO),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#d9d9d9")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, COLOR_SUAVE]),
    ]
    for columna in alineacion_derecha:
        estilo.append(("ALIGN", (columna, 1), (columna, -1), "RIGHT"))
    tabla.setStyle(TableStyle(estilo))
    return tabla


def _cabecera(titulo, subtitulo=None):
    elementos = [Paragraph(titulo, ESTILO_TITULO)]
    generado = datetime.now().strftime("%d/%m/%Y %H:%M")
    detalle = f"Generado el {generado}"
    if subtitulo:
        detalle = f"{subtitulo} &nbsp;•&nbsp; {detalle}"
    elementos.append(Paragraph(detalle, ESTILO_SUBTITULO))
    elementos.append(Spacer(1, 8 * mm))
    return elementos


def _documento(horizontal=False):
    buffer = BytesIO()
    documento = SimpleDocTemplate(
        buffer,
        pagesize=landscape(A4) if horizontal else A4,
        leftMargin=15 * mm,
        rightMargin=15 * mm,
        topMargin=15 * mm,
        bottomMargin=18 * mm,
        title="Reporte — El Restaurante de Mamá",
    )
    return buffer, documento


def _construir(documento, buffer, elementos):
    documento.build(elementos, onFirstPage=_pie_de_pagina, onLaterPages=_pie_de_pagina)
    buffer.seek(0)
    return buffer


def _dinero(valor):
    return f"$ {float(valor or 0):,.2f}"


def reporte_reservas(reservas, resumen, subtitulo=None):
    buffer, documento = _documento(horizontal=True)
    elementos = _cabecera("Reporte de reservas", subtitulo)

    if resumen:
        elementos.append(Paragraph("Resumen por estado", ESTILO_SECCION))
        elementos.append(
            _tabla(
                ["Estado", "Reservas", "Monto"],
                [
                    [r["estado"].capitalize(), r["cantidad"], _dinero(r["monto"])]
                    for r in resumen
                ],
                anchos=[60 * mm, 40 * mm, 45 * mm],
                alineacion_derecha=(1, 2),
            )
        )
        elementos.append(Spacer(1, 6 * mm))

    elementos.append(Paragraph("Detalle", ESTILO_SECCION))
    filas = [
        [
            r["id"],
            r["fecha"].strftime("%d/%m/%Y"),
            str(r["hora"])[:5],
            r["cliente_nombre"],
            r["cliente_email"],
            r["personas"],
            r["mesa_numero"] or "—",
            r["estado"].capitalize(),
            _dinero(r["total"]),
        ]
        for r in reservas
    ]
    elementos.append(
        _tabla(
            ["#", "Fecha", "Hora", "Cliente", "Email", "Pers.", "Mesa", "Estado", "Total"],
            filas or [["—"] * 9],
            anchos=[12 * mm, 22 * mm, 15 * mm, 45 * mm, 60 * mm, 14 * mm, 16 * mm, 25 * mm, 28 * mm],
            alineacion_derecha=(5, 8),
        )
    )
    return _construir(documento, buffer, elementos)


def reporte_catalogo(platos, con_imagenes=True):
    buffer, documento = _documento()
    elementos = _cabecera("Catálogo de platos", f"{len(platos)} platos registrados")

    filas = []
    for plato in platos:
        celda_imagen = "—"
        if con_imagenes and plato.get("imagen"):
            ruta = os.path.join(BASE_DIR, "static", plato["imagen"].replace("/", os.sep))
            if os.path.isfile(ruta) and not ruta.lower().endswith(".svg"):
                try:
                    celda_imagen = Image(ruta, width=22 * mm, height=16 * mm)
                except Exception:
                    celda_imagen = "—"
        filas.append(
            [
                celda_imagen,
                plato["nombre"],
                plato["categoria_nombre"],
                _dinero(plato["precio"]),
                "Sí" if plato["disponible"] else "No",
            ]
        )

    datos = [[Paragraph("<b>Imagen</b>", ESTILO_CELDA)] + [
        Paragraph(f"<b>{h}</b>", ESTILO_CELDA)
        for h in ["Plato", "Categoría", "Precio", "Disponible"]
    ]]
    for fila in filas:
        datos.append(
            [fila[0]] + [Paragraph(str(celda), ESTILO_CELDA) for celda in fila[1:]]
        )
    tabla = Table(datos, colWidths=[26 * mm, 55 * mm, 35 * mm, 30 * mm, 24 * mm], repeatRows=1)
    tabla.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), COLOR_PRIMARIO),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#d9d9d9")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("ALIGN", (0, 0), (0, -1), "CENTER"),
                ("ALIGN", (3, 1), (4, -1), "RIGHT"),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, COLOR_SUAVE]),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    elementos.append(tabla)
    return _construir(documento, buffer, elementos)


def reporte_platos_pedidos(platos, subtitulo=None):
    buffer, documento = _documento()
    elementos = _cabecera("Platos más pedidos", subtitulo)
    filas = [
        [i, p["nombre"], p["categoria"], int(p["unidades"]), _dinero(p["ingresos"])]
        for i, p in enumerate(platos, start=1)
    ]
    elementos.append(
        _tabla(
            ["#", "Plato", "Categoría", "Unidades", "Ingresos"],
            filas or [["—"] * 5],
            anchos=[12 * mm, 60 * mm, 40 * mm, 30 * mm, 38 * mm],
            alineacion_derecha=(3, 4),
        )
    )
    return _construir(documento, buffer, elementos)


def reporte_clientes(clientes):
    buffer, documento = _documento()
    elementos = _cabecera("Reporte de clientes", f"{len(clientes)} clientes registrados")
    filas = [
        [
            c["nombre"],
            c["email"],
            c["telefono"] or "—",
            int(c["reservas"]),
            _dinero(c["monto"]),
        ]
        for c in clientes
    ]
    elementos.append(
        _tabla(
            ["Cliente", "Email", "Teléfono", "Reservas", "Monto"],
            filas or [["—"] * 5],
            anchos=[45 * mm, 55 * mm, 30 * mm, 25 * mm, 25 * mm],
            alineacion_derecha=(3, 4),
        )
    )
    return _construir(documento, buffer, elementos)


def comprobante_reserva(reserva, detalle):
    """Comprobante individual: lo puede descargar el admin y el cliente dueño."""
    buffer, documento = _documento()
    elementos = _cabecera(
        f"Comprobante de reserva #{reserva['id']}", "El Restaurante de Mamá"
    )

    elementos.append(Paragraph("Datos de la cita", ESTILO_SECCION))
    elementos.append(
        _tabla(
            ["Campo", "Valor"],
            [
                ["Cliente", reserva["cliente_nombre"]],
                ["Email", reserva["cliente_email"]],
                ["Teléfono", reserva["cliente_telefono"] or "—"],
                ["Fecha", reserva["fecha"].strftime("%d/%m/%Y")],
                ["Hora", str(reserva["hora"])[:5]],
                ["Personas", reserva["personas"]],
                ["Mesa", reserva["mesa_numero"] or "Por asignar"],
                ["Estado", reserva["estado"].capitalize()],
                ["Notas", reserva["notas"] or "—"],
            ],
            anchos=[45 * mm, 115 * mm],
        )
    )

    elementos.append(Paragraph("Platos pre-ordenados", ESTILO_SECCION))
    filas = [
        [
            d["plato_nombre"],
            d["cantidad"],
            _dinero(d["precio_unitario"]),
            _dinero(d["subtotal"]),
        ]
        for d in detalle
    ]
    filas.append(["<b>Total</b>", "", "", f"<b>{_dinero(reserva['total'])}</b>"])
    elementos.append(
        _tabla(
            ["Plato", "Cantidad", "Precio", "Subtotal"],
            filas,
            anchos=[70 * mm, 28 * mm, 31 * mm, 31 * mm],
            alineacion_derecha=(1, 2, 3),
        )
    )
    return _construir(documento, buffer, elementos)
