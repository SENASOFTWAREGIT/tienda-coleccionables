"""Usuarios: autenticación y CRUD (roles admin / cliente)."""

from werkzeug.security import check_password_hash, generate_password_hash

from database.db import execute, query_all, query_one

CAMPOS = "id, nombre, email, telefono, rol, activo, creado_en"


def listar_usuarios(rol=None, busqueda=None):
    sql = f"SELECT {CAMPOS} FROM usuarios WHERE 1=1"
    params = []
    if rol:
        sql += " AND rol = %s"
        params.append(rol)
    if busqueda:
        sql += " AND (nombre LIKE %s OR email LIKE %s)"
        like = f"%{busqueda}%"
        params.extend([like, like])
    sql += " ORDER BY creado_en DESC"
    return query_all(sql, tuple(params))


def obtener_usuario(usuario_id):
    return query_one(f"SELECT {CAMPOS} FROM usuarios WHERE id = %s", (usuario_id,))


def obtener_por_email(email):
    return query_one("SELECT * FROM usuarios WHERE email = %s", (email,))


def email_disponible(email, excluir_id=None):
    sql = "SELECT id FROM usuarios WHERE email = %s"
    params = [email]
    if excluir_id:
        sql += " AND id <> %s"
        params.append(excluir_id)
    return query_one(sql, tuple(params)) is None


def crear_usuario(nombre, email, password, telefono=None, rol="cliente", activo=1):
    return execute(
        """INSERT INTO usuarios (nombre, email, telefono, password_hash, rol, activo)
           VALUES (%s, %s, %s, %s, %s, %s)""",
        (
            nombre,
            email,
            telefono,
            generate_password_hash(password, method="pbkdf2:sha256"),
            rol,
            activo,
        ),
    )


def actualizar_usuario(usuario_id, nombre, email, telefono=None, rol=None, activo=None):
    sql = "UPDATE usuarios SET nombre = %s, email = %s, telefono = %s"
    params = [nombre, email, telefono]
    if rol is not None:
        sql += ", rol = %s"
        params.append(rol)
    if activo is not None:
        sql += ", activo = %s"
        params.append(activo)
    sql += " WHERE id = %s"
    params.append(usuario_id)
    return execute(sql, tuple(params))


def cambiar_password(usuario_id, password):
    return execute(
        "UPDATE usuarios SET password_hash = %s WHERE id = %s",
        (generate_password_hash(password, method="pbkdf2:sha256"), usuario_id),
    )


def eliminar_usuario(usuario_id):
    return execute("DELETE FROM usuarios WHERE id = %s", (usuario_id,))


def verificar_credenciales(email, password):
    """Retorna el usuario si el email existe, está activo y la clave coincide."""
    usuario = obtener_por_email(email)
    if not usuario or not usuario["activo"]:
        return None
    if not check_password_hash(usuario["password_hash"], password):
        return None
    usuario.pop("password_hash", None)
    return usuario


def total_admins_activos(excluir_id=None):
    sql = "SELECT COUNT(*) AS total FROM usuarios WHERE rol = 'admin' AND activo = 1"
    params = []
    if excluir_id:
        sql += " AND id <> %s"
        params.append(excluir_id)
    return query_one(sql, tuple(params))["total"]
