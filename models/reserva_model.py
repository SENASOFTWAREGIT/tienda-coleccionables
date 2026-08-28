"""Reservas (citas) y su detalle de platos pre-ordenados."""

from decimal import Decimal

from database.db import get_cursor, query_all, query_one

ESTADOS = ("pendiente", "confirmada", "cancelada", "completada")

SELECT_BASE = """
    SELECT r.*, u.nombre AS cliente_nombre, u.email AS cliente_email,
           u.telefono AS cliente_telefono, m.numero AS mesa_numero
    FROM reservas r
    JOIN usuarios u ON u.id = r.usuario_id
    LEFT JOIN mesas m ON m.id = r.mesa_id
"""


def listar_reservas(usuario_id=None, estado=None, desde=None, hasta=None, busqueda=None):
    sql = SELECT_BASE + " WHERE 1=1"
    params = []
    if usuario_id:
        sql += " AND r.usuario_id = %s"
        params.append(usuario_id)
    if estado:
        sql += " AND r.estado = %s"
        params.append(estado)
    if desde:
        sql += " AND r.fecha >= %s"
        params.append(desde)
    if hasta:
        sql += " AND r.fecha <= %s"
        params.append(hasta)
    if busqueda:
        sql += " AND (u.nombre LIKE %s OR u.email LIKE %s)"
        like = f"%{busqueda}%"
        params.extend([like, like])
    sql += " ORDER BY r.fecha DESC, r.hora DESC"
    return query_all(sql, tuple(params))


def obtener_reserva(reserva_id, usuario_id=None):
    sql = SELECT_BASE + " WHERE r.id = %s"
    params = [reserva_id]
    if usuario_id:
        sql += " AND r.usuario_id = %s"
        params.append(usuario_id)
    return query_one(sql, tuple(params))


def obtener_detalle(reserva_id):
    return query_all(
        """SELECT d.*, p.nombre AS plato_nombre, p.imagen AS plato_imagen,
                  (d.cantidad * d.precio_unitario) AS subtotal
           FROM reserva_detalle d
           JOIN platos p ON p.id = d.plato_id
           WHERE d.reserva_id = %s
           ORDER BY p.nombre""",
        (reserva_id,),
    )


def _guardar_detalle(cursor, reserva_id, items):
    """items: lista de (plato_id, cantidad). Retorna el total calculado."""
    cursor.execute("DELETE FROM reserva_detalle WHERE reserva_id = %s", (reserva_id,))
    total = Decimal("0.00")
    for plato_id, cantidad in items:
        cursor.execute("SELECT precio FROM platos WHERE id = %s", (plato_id,))
        fila = cursor.fetchone()
        if not fila:
            continue
        precio = Decimal(str(fila["precio"]))
        cursor.execute(
            """INSERT INTO reserva_detalle (reserva_id, plato_id, cantidad, precio_unitario)
               VALUES (%s, %s, %s, %s)""",
            (reserva_id, plato_id, cantidad, precio),
        )
        total += precio * cantidad
    cursor.execute("UPDATE reservas SET total = %s WHERE id = %s", (total, reserva_id))
    return total


def crear_reserva(
    usuario_id, fecha, hora, personas, notas=None, mesa_id=None, estado="pendiente", items=None
):
    """Crea la reserva y su detalle en una sola transacción."""
    with get_cursor(commit=True) as cursor:
        cursor.execute(
            """INSERT INTO reservas (usuario_id, mesa_id, fecha, hora, personas, estado, notas)
               VALUES (%s, %s, %s, %s, %s, %s, %s)""",
            (usuario_id, mesa_id, fecha, hora, personas, estado, notas),
        )
        reserva_id = cursor.lastrowid
        _guardar_detalle(cursor, reserva_id, items or [])
        return reserva_id


def actualizar_reserva(
    reserva_id, fecha, hora, personas, notas=None, mesa_id=None, estado=None, items=None
):
    with get_cursor(commit=True) as cursor:
        sql = "UPDATE reservas SET fecha = %s, hora = %s, personas = %s, notas = %s, mesa_id = %s"
        params = [fecha, hora, personas, notas, mesa_id]
        if estado is not None:
            sql += ", estado = %s"
            params.append(estado)
        sql += " WHERE id = %s"
        params.append(reserva_id)
        cursor.execute(sql, tuple(params))
        if items is not None:
            _guardar_detalle(cursor, reserva_id, items)
        return reserva_id


def cambiar_estado(reserva_id, estado):
    with get_cursor(commit=True) as cursor:
        cursor.execute("UPDATE reservas SET estado = %s WHERE id = %s", (estado, reserva_id))
        return cursor.rowcount


def eliminar_reserva(reserva_id):
    with get_cursor(commit=True) as cursor:
        cursor.execute("DELETE FROM reservas WHERE id = %s", (reserva_id,))
        return cursor.rowcount


def hay_conflicto_horario(usuario_id, fecha, hora, excluir_reserva_id=None):
    """Un cliente no puede tener dos citas vigentes a la misma fecha y hora."""
    sql = """SELECT id FROM reservas
             WHERE usuario_id = %s AND fecha = %s AND hora = %s
               AND estado IN ('pendiente', 'confirmada')"""
    params = [usuario_id, fecha, hora]
    if excluir_reserva_id:
        sql += " AND id <> %s"
        params.append(excluir_reserva_id)
    return query_one(sql, tuple(params)) is not None
