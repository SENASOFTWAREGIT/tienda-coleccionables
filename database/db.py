"""Capa de acceso a MySQL: conexión con pool y helpers de consulta."""

from contextlib import contextmanager

import mysql.connector
from mysql.connector import pooling

from config import Config

_pool = None


def _get_pool():
    global _pool
    if _pool is None:
        _pool = pooling.MySQLConnectionPool(
            pool_name="restaurante_pool",
            pool_size=5,
            pool_reset_session=True,
            host=Config.DB_HOST,
            port=Config.DB_PORT,
            user=Config.DB_USER,
            password=Config.DB_PASSWORD,
            database=Config.DB_NAME,
            charset="utf8mb4",
            autocommit=False,
        )
    return _pool


@contextmanager
def get_connection():
    """Entrega una conexión del pool y la devuelve al terminar."""
    conexion = _get_pool().get_connection()
    try:
        yield conexion
    finally:
        conexion.close()


@contextmanager
def get_cursor(dictionary=True, commit=False):
    """Cursor listo para usar; hace commit/rollback automáticamente."""
    with get_connection() as conexion:
        cursor = conexion.cursor(dictionary=dictionary)
        try:
            yield cursor
            if commit:
                conexion.commit()
        except Exception:
            conexion.rollback()
            raise
        finally:
            cursor.close()


def query_all(sql, params=None):
    with get_cursor() as cursor:
        cursor.execute(sql, params or ())
        return cursor.fetchall()


def query_one(sql, params=None):
    with get_cursor() as cursor:
        cursor.execute(sql, params or ())
        return cursor.fetchone()


def execute(sql, params=None):
    """Ejecuta INSERT/UPDATE/DELETE y retorna el lastrowid o filas afectadas."""
    with get_cursor(commit=True) as cursor:
        cursor.execute(sql, params or ())
        return cursor.lastrowid or cursor.rowcount


def probar_conexion():
    try:
        with get_connection() as conexion:
            return conexion.is_connected()
    except mysql.connector.Error:
        return False
