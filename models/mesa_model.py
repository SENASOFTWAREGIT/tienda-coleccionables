"""Mesas del restaurante."""

from database.db import execute, query_all, query_one


def listar_mesas(solo_activas=False):
    sql = "SELECT * FROM mesas"
    if solo_activas:
        sql += " WHERE activa = 1"
    sql += " ORDER BY CAST(numero AS UNSIGNED), numero"
    return query_all(sql)


def obtener_mesa(mesa_id):
    return query_one("SELECT * FROM mesas WHERE id = %s", (mesa_id,))


def crear_mesa(numero, capacidad, ubicacion=None, activa=1):
    return execute(
        "INSERT INTO mesas (numero, capacidad, ubicacion, activa) VALUES (%s, %s, %s, %s)",
        (numero, capacidad, ubicacion, activa),
    )


def actualizar_mesa(mesa_id, numero, capacidad, ubicacion=None, activa=1):
    return execute(
        "UPDATE mesas SET numero = %s, capacidad = %s, ubicacion = %s, activa = %s WHERE id = %s",
        (numero, capacidad, ubicacion, activa, mesa_id),
    )


def eliminar_mesa(mesa_id):
    return execute("DELETE FROM mesas WHERE id = %s", (mesa_id,))


def mesas_disponibles(fecha, hora, personas, excluir_reserva_id=None):
    """Mesas activas con capacidad suficiente y sin reserva vigente a esa fecha/hora."""
    sql = """
        SELECT m.* FROM mesas m
        WHERE m.activa = 1 AND m.capacidad >= %s
          AND m.id NOT IN (
              SELECT r.mesa_id FROM reservas r
              WHERE r.mesa_id IS NOT NULL
                AND r.fecha = %s AND r.hora = %s
                AND r.estado IN ('pendiente', 'confirmada')
    """
    params = [personas, fecha, hora]
    if excluir_reserva_id:
        sql += " AND r.id <> %s"
        params.append(excluir_reserva_id)
    sql += ") ORDER BY m.capacidad, CAST(m.numero AS UNSIGNED)"
    return query_all(sql, tuple(params))
