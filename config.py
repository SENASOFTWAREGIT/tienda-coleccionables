import os

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "cambia-esta-clave-en-produccion")

    DB_HOST = os.getenv("DB_HOST", "localhost")
    DB_PORT = int(os.getenv("DB_PORT", "3306"))
    DB_USER = os.getenv("DB_USER", "root")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "")
    DB_NAME = os.getenv("DB_NAME", "citas_el_restaurante_de_mama")

    UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "uploads", "platos")
    ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp"}
    MAX_CONTENT_LENGTH = 4 * 1024 * 1024

    RESERVA_HORA_APERTURA = os.getenv("RESERVA_HORA_APERTURA", "11:00")
    RESERVA_HORA_CIERRE = os.getenv("RESERVA_HORA_CIERRE", "22:00")
