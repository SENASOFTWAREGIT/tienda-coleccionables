"""Validaciones compartidas por los formularios."""

import re
from datetime import date, datetime

from config import Config

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[a-zA-Z]{2,}$")


def limpiar(valor):
    return (valor or "").strip()


def email_valido(email):
    return bool(EMAIL_RE.match(email or ""))


def password_valida(password):
    return len(password or "") >= 6


def parse_fecha(valor):
    try:
        return datetime.strptime(limpiar(valor), "%Y-%m-%d").date()
    except ValueError:
        return None


def parse_hora(valor):
    texto = limpiar(valor)
    for formato in ("%H:%M", "%H:%M:%S"):
        try:
            return datetime.strptime(texto, formato).time()
        except ValueError:
            continue
    return None


def parse_entero(valor, minimo=None, maximo=None):
    try:
        numero = int(limpiar(valor))
    except (TypeError, ValueError):
        return None
    if minimo is not None and numero < minimo:
        return None
    if maximo is not None and numero > maximo:
        return None
    return numero


def parse_decimal(valor, minimo=0):
    try:
        numero = float(limpiar(valor).replace(",", "."))
    except (TypeError, ValueError):
        return None
    if numero < minimo:
        return None
    return round(numero, 2)


def validar_datos_reserva(form, permitir_pasado=False):
    """Valida el formulario de reserva. Retorna (datos, errores)."""
    errores = []
    fecha = parse_fecha(form.get("fecha"))
    hora = parse_hora(form.get("hora"))
    personas = parse_entero(form.get("personas"), minimo=1, maximo=30)

    if fecha is None:
        errores.append("La fecha no es válida.")
    elif not permitir_pasado and fecha < date.today():
        errores.append("La fecha no puede ser anterior a hoy.")

    if hora is None:
        errores.append("La hora no es válida.")
    else:
        apertura = parse_hora(Config.RESERVA_HORA_APERTURA)
        cierre = parse_hora(Config.RESERVA_HORA_CIERRE)
        if apertura and cierre and not (apertura <= hora <= cierre):
            errores.append(
                f"El horario de atención es de {Config.RESERVA_HORA_APERTURA} "
                f"a {Config.RESERVA_HORA_CIERRE}."
            )

    if personas is None:
        errores.append("La cantidad de personas debe estar entre 1 y 30.")

    datos = {
        "fecha": fecha,
        "hora": hora.strftime("%H:%M:%S") if hora else None,
        "personas": personas,
        "notas": limpiar(form.get("notas")) or None,
    }
    return datos, errores


def leer_items_pedido(form):
    """Lee los pares plato_<id> / cantidad_<id> del formulario de reserva."""
    items = []
    for clave, valor in form.items():
        if not clave.startswith("plato_"):
            continue
        plato_id = parse_entero(clave.replace("plato_", ""), minimo=1)
        if plato_id is None or not limpiar(valor):
            continue
        cantidad = parse_entero(form.get(f"cantidad_{plato_id}", "1"), minimo=1, maximo=50)
        if cantidad:
            items.append((plato_id, cantidad))
    return items
