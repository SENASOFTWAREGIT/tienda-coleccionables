"""Guardado de las imágenes del catálogo."""

import os
import uuid

from werkzeug.utils import secure_filename

from config import Config

RUTA_RELATIVA = "uploads/platos"
IMAGEN_POR_DEFECTO = "img/plato-placeholder.svg"


def extension_permitida(nombre_archivo):
    return (
        "." in nombre_archivo
        and nombre_archivo.rsplit(".", 1)[1].lower() in Config.ALLOWED_EXTENSIONS
    )


def guardar_imagen(archivo):
    """Guarda la imagen subida y retorna su ruta relativa dentro de /static.

    Retorna None si no se envió archivo; lanza ValueError si la extensión no sirve.
    """
    if archivo is None or not archivo.filename:
        return None
    if not extension_permitida(archivo.filename):
        raise ValueError(
            "Formato de imagen no permitido. Usa: "
            + ", ".join(sorted(Config.ALLOWED_EXTENSIONS))
        )
    extension = archivo.filename.rsplit(".", 1)[1].lower()
    base = secure_filename(archivo.filename.rsplit(".", 1)[0])[:40] or "plato"
    nombre = f"{base}-{uuid.uuid4().hex[:8]}.{extension}"
    os.makedirs(Config.UPLOAD_FOLDER, exist_ok=True)
    archivo.save(os.path.join(Config.UPLOAD_FOLDER, nombre))
    return f"{RUTA_RELATIVA}/{nombre}"


def eliminar_imagen(ruta_relativa):
    """Borra del disco una imagen subida (nunca las imágenes semilla de /static/img)."""
    if not ruta_relativa or not ruta_relativa.startswith(RUTA_RELATIVA + "/"):
        return False
    nombre = os.path.basename(ruta_relativa)
    destino = os.path.join(Config.UPLOAD_FOLDER, nombre)
    if os.path.isfile(destino):
        os.remove(destino)
        return True
    return False
