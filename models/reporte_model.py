"""Consultas agregadas que alimentan el dashboard y los reportes PDF."""

from database.db import query_all, query_one


def resumen_general():
    return {
        "usuarios": query_one("SELECT COUNT(*) AS t FROM usuarios WHERE rol = 'cliente'")["t"],
        "platos": query_one("SELECT COUNT(*) AS t FROM platos")["t"],
        "reservas": query_one("SELECT COUNT(*) AS t FROM reservas")["t"],
        "reservas_hoy": query_one(
            "SELECT COUNT(*) AS t FROM reservas WHERE fecha = CURDATE()"
        )["t"],
        "pendientes": query_one(
            "SELECT COUNT(*) AS t FROM reservas WHERE estado = 'pendiente'"
        )["t"],
        "ingresos": query_one(
            "SELECT COALESCE(SUM(total), 0) AS t FROM reservas WHERE estado IN ('confirmada','completada')"
        )["t"],
    }


def reservas_por_estado(desde=None, hasta=None):
    sql = """SELECT estado, COUNT(*) AS cantidad, COALESCE(SUM(total), 0) AS monto
             FROM reservas WHERE 1=1"""
    params = []
    if desde:
        sql += " AND fecha >= %s"
        params.append(desde)
    if hasta:
        sql += " AND fecha <= %s"
        params.append(hasta)
    sql += " GROUP BY estado ORDER BY estado"
    return query_all(sql, tuple(params))


def platos_mas_pedidos(desde=None, hasta=None, limite=20):
    sql = """
        SELECT p.nombre, c.nombre AS categoria, SUM(d.cantidad) AS unidades,
               SUM(d.cantidad * d.precio_unitario) AS ingresos
        FROM reserva_detalle d
        JOIN platos p ON p.id = d.plato_id
        JOIN categorias c ON c.id = p.categoria_id
        JOIN reservas r ON r.id = d.reserva_id
        WHERE r.estado <> 'cancelada'
    """
    params = []
    if desde:
        sql += " AND r.fecha >= %s"
        params.append(desde)
    if hasta:
        sql += " AND r.fecha <= %s"
        params.append(hasta)
    sql += " GROUP BY p.id, p.nombre, c.nombre ORDER BY unidades DESC LIMIT %s"
    params.append(limite)
    return query_all(sql, tuple(params))


def clientes_frecuentes(limite=20):
    return query_all(
        """SELECT u.nombre, u.email, u.telefono, COUNT(r.id) AS reservas,
                  COALESCE(SUM(r.total), 0) AS monto
           FROM usuarios u
           LEFT JOIN reservas r ON r.usuario_id = u.id AND r.estado <> 'cancelada'
           WHERE u.rol = 'cliente'
           GROUP BY u.id, u.nombre, u.email, u.telefono
           ORDER BY reservas DESC, monto DESC
           LIMIT %s""",
        (limite,),
    )


def reservas_por_dia(desde=None, hasta=None):
    sql = """SELECT fecha, COUNT(*) AS cantidad, COALESCE(SUM(total), 0) AS monto
             FROM reservas WHERE estado <> 'cancelada'"""
    params = []
    if desde:
        sql += " AND fecha >= %s"
        params.append(desde)
    if hasta:
        sql += " AND fecha <= %s"
        params.append(hasta)
    sql += " GROUP BY fecha ORDER BY fecha"
    return query_all(sql, tuple(params))
