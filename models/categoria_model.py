"""Categorías del catálogo."""

from database.db import execute, query_all, query_one


def listar_categorias(solo_activas=False):
    sql = """SELECT c.*, (SELECT COUNT(*) FROM platos p WHERE p.categoria_id = c.id) AS total_platos
             FROM categorias c"""
    if solo_activas:
        sql += " WHERE c.activo = 1"
    sql += " ORDER BY c.nombre"
    return query_all(sql)


def obtener_categoria(categoria_id):
    return query_one("SELECT * FROM categorias WHERE id = %s", (categoria_id,))


def crear_categoria(nombre, descripcion=None, activo=1):
    return execute(
        "INSERT INTO categorias (nombre, descripcion, activo) VALUES (%s, %s, %s)",
        (nombre, descripcion, activo),
    )


def actualizar_categoria(categoria_id, nombre, descripcion=None, activo=1):
    return execute(
        "UPDATE categorias SET nombre = %s, descripcion = %s, activo = %s WHERE id = %s",
        (nombre, descripcion, activo, categoria_id),
    )


def eliminar_categoria(categoria_id):
    return execute("DELETE FROM categorias WHERE id = %s", (categoria_id,))


def tiene_platos(categoria_id):
    fila = query_one(
        "SELECT COUNT(*) AS total FROM platos WHERE categoria_id = %s", (categoria_id,)
    )
    return fila["total"] > 0
