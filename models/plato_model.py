"""Platos del catálogo (incluye la imagen que se muestra al cliente)."""

from database.db import execute, query_all, query_one

SELECT_BASE = """
    SELECT p.*, c.nombre AS categoria_nombre
    FROM platos p
    JOIN categorias c ON c.id = p.categoria_id
"""


def listar_platos(categoria_id=None, busqueda=None, solo_disponibles=False):
    sql = SELECT_BASE + " WHERE 1=1"
    params = []
    if categoria_id:
        sql += " AND p.categoria_id = %s"
        params.append(categoria_id)
    if busqueda:
        sql += " AND (p.nombre LIKE %s OR p.descripcion LIKE %s)"
        like = f"%{busqueda}%"
        params.extend([like, like])
    if solo_disponibles:
        sql += " AND p.disponible = 1 AND c.activo = 1"
    sql += " ORDER BY c.nombre, p.nombre"
    return query_all(sql, tuple(params))


def obtener_plato(plato_id):
    return query_one(SELECT_BASE + " WHERE p.id = %s", (plato_id,))


def crear_plato(categoria_id, nombre, descripcion, precio, imagen=None, disponible=1):
    return execute(
        """INSERT INTO platos (categoria_id, nombre, descripcion, precio, imagen, disponible)
           VALUES (%s, %s, %s, %s, %s, %s)""",
        (categoria_id, nombre, descripcion, precio, imagen, disponible),
    )


def actualizar_plato(
    plato_id, categoria_id, nombre, descripcion, precio, imagen=None, disponible=1
):
    """Si imagen es None se conserva la imagen actual."""
    sql = """UPDATE platos SET categoria_id = %s, nombre = %s, descripcion = %s,
                               precio = %s, disponible = %s"""
    params = [categoria_id, nombre, descripcion, precio, disponible]
    if imagen is not None:
        sql += ", imagen = %s"
        params.append(imagen)
    sql += " WHERE id = %s"
    params.append(plato_id)
    return execute(sql, tuple(params))


def eliminar_plato(plato_id):
    return execute("DELETE FROM platos WHERE id = %s", (plato_id,))


def esta_en_reservas(plato_id):
    fila = query_one(
        "SELECT COUNT(*) AS total FROM reserva_detalle WHERE plato_id = %s", (plato_id,)
    )
    return fila["total"] > 0


def platos_por_ids(ids):
    if not ids:
        return []
    marcadores = ", ".join(["%s"] * len(ids))
    return query_all(
        f"SELECT * FROM platos WHERE id IN ({marcadores}) AND disponible = 1", tuple(ids)
    )
