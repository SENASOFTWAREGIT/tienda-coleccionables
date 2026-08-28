"""Panel de administración: control total sobre usuarios, catálogo y reservas."""

from flask import (
    Blueprint,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from models import (
    categoria_model,
    mesa_model,
    plato_model,
    reporte_model,
    reserva_model,
    usuario_model,
)
from utils.decorators import admin_requerido
from utils.uploads import eliminar_imagen, guardar_imagen
from utils.validators import (
    email_valido,
    leer_items_pedido,
    limpiar,
    parse_decimal,
    parse_entero,
    password_valida,
    validar_datos_reserva,
)

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


@admin_bp.before_request
@admin_requerido
def solo_admin():
    """Protege todas las rutas del blueprint."""
    return


# ---------------------------------------------------------------- dashboard
@admin_bp.route("/")
def dashboard():
    return render_template(
        "admin/dashboard.html",
        resumen=reporte_model.resumen_general(),
        proximas=reserva_model.listar_reservas(estado="pendiente")[:8],
        top_platos=reporte_model.platos_mas_pedidos(limite=5),
    )


# ----------------------------------------------------------------- usuarios
@admin_bp.route("/usuarios")
def usuarios():
    return render_template(
        "admin/usuarios/lista.html",
        usuarios=usuario_model.listar_usuarios(
            rol=request.args.get("rol") or None,
            busqueda=limpiar(request.args.get("q")) or None,
        ),
        rol=request.args.get("rol", ""),
        busqueda=limpiar(request.args.get("q")),
    )


@admin_bp.route("/usuarios/nuevo", methods=["GET", "POST"])
def usuario_nuevo():
    if request.method == "POST":
        datos = {
            "nombre": limpiar(request.form.get("nombre")),
            "email": limpiar(request.form.get("email")).lower(),
            "telefono": limpiar(request.form.get("telefono")),
            "rol": request.form.get("rol", "cliente"),
            "activo": 1 if request.form.get("activo") else 0,
        }
        password = request.form.get("password") or ""

        errores = []
        if len(datos["nombre"]) < 3:
            errores.append("El nombre debe tener al menos 3 caracteres.")
        if not email_valido(datos["email"]):
            errores.append("El correo no es válido.")
        elif not usuario_model.email_disponible(datos["email"]):
            errores.append("Ese correo ya está registrado.")
        if not password_valida(password):
            errores.append("La contraseña debe tener al menos 6 caracteres.")
        if datos["rol"] not in ("admin", "cliente"):
            errores.append("Rol inválido.")

        if errores:
            for error in errores:
                flash(error, "danger")
            return render_template("admin/usuarios/form.html", editado=datos, accion="Crear"), 400

        usuario_model.crear_usuario(password=password, **datos)
        flash("Usuario creado correctamente.", "success")
        return redirect(url_for("admin.usuarios"))

    return render_template(
        "admin/usuarios/form.html",
        editado={"rol": "cliente", "activo": 1},
        accion="Crear",
    )


@admin_bp.route("/usuarios/<int:usuario_id>/editar", methods=["GET", "POST"])
def usuario_editar(usuario_id):
    usuario = usuario_model.obtener_usuario(usuario_id)
    if not usuario:
        flash("Usuario no encontrado.", "danger")
        return redirect(url_for("admin.usuarios"))

    if request.method == "POST":
        datos = {
            "nombre": limpiar(request.form.get("nombre")),
            "email": limpiar(request.form.get("email")).lower(),
            "telefono": limpiar(request.form.get("telefono")),
            "rol": request.form.get("rol", usuario["rol"]),
            "activo": 1 if request.form.get("activo") else 0,
        }
        password = request.form.get("password") or ""

        errores = []
        if len(datos["nombre"]) < 3:
            errores.append("El nombre debe tener al menos 3 caracteres.")
        if not email_valido(datos["email"]):
            errores.append("El correo no es válido.")
        elif not usuario_model.email_disponible(datos["email"], excluir_id=usuario_id):
            errores.append("Ese correo ya pertenece a otro usuario.")
        if password and not password_valida(password):
            errores.append("La nueva contraseña debe tener al menos 6 caracteres.")
        # No dejar el sistema sin ningún admin activo.
        deja_de_ser_admin = usuario["rol"] == "admin" and (
            datos["rol"] != "admin" or not datos["activo"]
        )
        if deja_de_ser_admin and usuario_model.total_admins_activos(excluir_id=usuario_id) == 0:
            errores.append("Debe existir al menos un administrador activo.")

        if errores:
            for error in errores:
                flash(error, "danger")
            return (
                render_template(
                    "admin/usuarios/form.html",
                    editado={**usuario, **datos},
                    accion="Editar",
                ),
                400,
            )

        usuario_model.actualizar_usuario(usuario_id, **datos)
        if password:
            usuario_model.cambiar_password(usuario_id, password)
        if usuario_id == session["usuario_id"]:
            session["usuario_nombre"] = datos["nombre"]
            session["usuario_email"] = datos["email"]
            session["usuario_rol"] = datos["rol"]
        flash("Usuario actualizado.", "success")
        return redirect(url_for("admin.usuarios"))

    return render_template("admin/usuarios/form.html", editado=usuario, accion="Editar")


@admin_bp.route("/usuarios/<int:usuario_id>/eliminar", methods=["POST"])
def usuario_eliminar(usuario_id):
    if usuario_id == session["usuario_id"]:
        flash("No puedes eliminar tu propia cuenta.", "warning")
        return redirect(url_for("admin.usuarios"))
    usuario = usuario_model.obtener_usuario(usuario_id)
    if not usuario:
        flash("Usuario no encontrado.", "danger")
    elif usuario["rol"] == "admin" and usuario_model.total_admins_activos(excluir_id=usuario_id) == 0:
        flash("Debe existir al menos un administrador activo.", "danger")
    else:
        usuario_model.eliminar_usuario(usuario_id)
        flash("Usuario eliminado junto con sus reservas.", "info")
    return redirect(url_for("admin.usuarios"))


# --------------------------------------------------------------- categorías
@admin_bp.route("/categorias")
def categorias():
    return render_template(
        "admin/categorias/lista.html", categorias=categoria_model.listar_categorias()
    )


@admin_bp.route("/categorias/nueva", methods=["GET", "POST"])
def categoria_nueva():
    if request.method == "POST":
        nombre = limpiar(request.form.get("nombre"))
        descripcion = limpiar(request.form.get("descripcion")) or None
        activo = 1 if request.form.get("activo") else 0
        if len(nombre) < 3:
            flash("El nombre debe tener al menos 3 caracteres.", "danger")
            return (
                render_template(
                    "admin/categorias/form.html",
                    categoria={"nombre": nombre, "descripcion": descripcion, "activo": activo},
                    accion="Crear",
                ),
                400,
            )
        categoria_model.crear_categoria(nombre, descripcion, activo)
        flash("Categoría creada.", "success")
        return redirect(url_for("admin.categorias"))
    return render_template(
        "admin/categorias/form.html", categoria={"activo": 1}, accion="Crear"
    )


@admin_bp.route("/categorias/<int:categoria_id>/editar", methods=["GET", "POST"])
def categoria_editar(categoria_id):
    categoria = categoria_model.obtener_categoria(categoria_id)
    if not categoria:
        flash("Categoría no encontrada.", "danger")
        return redirect(url_for("admin.categorias"))
    if request.method == "POST":
        nombre = limpiar(request.form.get("nombre"))
        descripcion = limpiar(request.form.get("descripcion")) or None
        activo = 1 if request.form.get("activo") else 0
        if len(nombre) < 3:
            flash("El nombre debe tener al menos 3 caracteres.", "danger")
            return (
                render_template(
                    "admin/categorias/form.html", categoria=categoria, accion="Editar"
                ),
                400,
            )
        categoria_model.actualizar_categoria(categoria_id, nombre, descripcion, activo)
        flash("Categoría actualizada.", "success")
        return redirect(url_for("admin.categorias"))
    return render_template(
        "admin/categorias/form.html", categoria=categoria, accion="Editar"
    )


@admin_bp.route("/categorias/<int:categoria_id>/eliminar", methods=["POST"])
def categoria_eliminar(categoria_id):
    if categoria_model.tiene_platos(categoria_id):
        flash("No puedes eliminar una categoría con platos asociados.", "warning")
    else:
        categoria_model.eliminar_categoria(categoria_id)
        flash("Categoría eliminada.", "info")
    return redirect(url_for("admin.categorias"))


# ------------------------------------------------------------------- platos
def _leer_form_plato():
    return {
        "categoria_id": parse_entero(request.form.get("categoria_id"), minimo=1),
        "nombre": limpiar(request.form.get("nombre")),
        "descripcion": limpiar(request.form.get("descripcion")) or None,
        "precio": parse_decimal(request.form.get("precio")),
        "disponible": 1 if request.form.get("disponible") else 0,
    }


@admin_bp.route("/platos")
def platos():
    return render_template(
        "admin/platos/lista.html",
        platos=plato_model.listar_platos(
            categoria_id=parse_entero(request.args.get("categoria"), minimo=1),
            busqueda=limpiar(request.args.get("q")) or None,
        ),
        categorias=categoria_model.listar_categorias(),
        categoria_id=parse_entero(request.args.get("categoria"), minimo=1),
        busqueda=limpiar(request.args.get("q")),
    )


@admin_bp.route("/platos/nuevo", methods=["GET", "POST"])
def plato_nuevo():
    categorias_disponibles = categoria_model.listar_categorias()
    if request.method == "POST":
        datos = _leer_form_plato()
        errores = []
        if len(datos["nombre"]) < 3:
            errores.append("El nombre del plato debe tener al menos 3 caracteres.")
        if datos["precio"] is None:
            errores.append("El precio debe ser un número mayor o igual a 0.")
        if not datos["categoria_id"] or not categoria_model.obtener_categoria(datos["categoria_id"]):
            errores.append("Selecciona una categoría válida.")

        imagen = None
        if not errores:
            try:
                imagen = guardar_imagen(request.files.get("imagen"))
            except ValueError as error:
                errores.append(str(error))

        if errores:
            for error in errores:
                flash(error, "danger")
            return (
                render_template(
                    "admin/platos/form.html",
                    plato=datos,
                    categorias=categorias_disponibles,
                    accion="Crear",
                ),
                400,
            )

        plato_model.crear_plato(imagen=imagen, **datos)
        flash("Plato agregado al catálogo.", "success")
        return redirect(url_for("admin.platos"))

    return render_template(
        "admin/platos/form.html",
        plato={"disponible": 1},
        categorias=categorias_disponibles,
        accion="Crear",
    )


@admin_bp.route("/platos/<int:plato_id>/editar", methods=["GET", "POST"])
def plato_editar(plato_id):
    plato = plato_model.obtener_plato(plato_id)
    if not plato:
        flash("Plato no encontrado.", "danger")
        return redirect(url_for("admin.platos"))
    categorias_disponibles = categoria_model.listar_categorias()

    if request.method == "POST":
        datos = _leer_form_plato()
        errores = []
        if len(datos["nombre"]) < 3:
            errores.append("El nombre del plato debe tener al menos 3 caracteres.")
        if datos["precio"] is None:
            errores.append("El precio debe ser un número mayor o igual a 0.")
        if not datos["categoria_id"] or not categoria_model.obtener_categoria(datos["categoria_id"]):
            errores.append("Selecciona una categoría válida.")

        imagen = None
        if not errores:
            try:
                imagen = guardar_imagen(request.files.get("imagen"))
            except ValueError as error:
                errores.append(str(error))

        if errores:
            for error in errores:
                flash(error, "danger")
            return (
                render_template(
                    "admin/platos/form.html",
                    plato={**plato, **datos},
                    categorias=categorias_disponibles,
                    accion="Editar",
                ),
                400,
            )

        plato_model.actualizar_plato(plato_id, imagen=imagen, **datos)
        if imagen and plato["imagen"]:
            eliminar_imagen(plato["imagen"])
        flash("Plato actualizado.", "success")
        return redirect(url_for("admin.platos"))

    return render_template(
        "admin/platos/form.html",
        plato=plato,
        categorias=categorias_disponibles,
        accion="Editar",
    )


@admin_bp.route("/platos/<int:plato_id>/eliminar", methods=["POST"])
def plato_eliminar(plato_id):
    plato = plato_model.obtener_plato(plato_id)
    if not plato:
        flash("Plato no encontrado.", "danger")
    elif plato_model.esta_en_reservas(plato_id):
        flash(
            "Ese plato aparece en reservas existentes: márcalo como no disponible en lugar de eliminarlo.",
            "warning",
        )
    else:
        plato_model.eliminar_plato(plato_id)
        eliminar_imagen(plato["imagen"])
        flash("Plato eliminado.", "info")
    return redirect(url_for("admin.platos"))


# -------------------------------------------------------------------- mesas
@admin_bp.route("/mesas")
def mesas():
    return render_template("admin/mesas/lista.html", mesas=mesa_model.listar_mesas())


@admin_bp.route("/mesas/nueva", methods=["GET", "POST"])
def mesa_nueva():
    if request.method == "POST":
        numero = limpiar(request.form.get("numero"))
        capacidad = parse_entero(request.form.get("capacidad"), minimo=1, maximo=30)
        ubicacion = limpiar(request.form.get("ubicacion")) or None
        activa = 1 if request.form.get("activa") else 0
        if not numero or capacidad is None:
            flash("Número obligatorio y capacidad entre 1 y 30.", "danger")
            return (
                render_template(
                    "admin/mesas/form.html",
                    mesa={"numero": numero, "capacidad": capacidad, "ubicacion": ubicacion},
                    accion="Crear",
                ),
                400,
            )
        mesa_model.crear_mesa(numero, capacidad, ubicacion, activa)
        flash("Mesa creada.", "success")
        return redirect(url_for("admin.mesas"))
    return render_template(
        "admin/mesas/form.html", mesa={"capacidad": 4, "activa": 1}, accion="Crear"
    )


@admin_bp.route("/mesas/<int:mesa_id>/editar", methods=["GET", "POST"])
def mesa_editar(mesa_id):
    mesa = mesa_model.obtener_mesa(mesa_id)
    if not mesa:
        flash("Mesa no encontrada.", "danger")
        return redirect(url_for("admin.mesas"))
    if request.method == "POST":
        numero = limpiar(request.form.get("numero"))
        capacidad = parse_entero(request.form.get("capacidad"), minimo=1, maximo=30)
        ubicacion = limpiar(request.form.get("ubicacion")) or None
        activa = 1 if request.form.get("activa") else 0
        if not numero or capacidad is None:
            flash("Número obligatorio y capacidad entre 1 y 30.", "danger")
            return render_template("admin/mesas/form.html", mesa=mesa, accion="Editar"), 400
        mesa_model.actualizar_mesa(mesa_id, numero, capacidad, ubicacion, activa)
        flash("Mesa actualizada.", "success")
        return redirect(url_for("admin.mesas"))
    return render_template("admin/mesas/form.html", mesa=mesa, accion="Editar")


@admin_bp.route("/mesas/<int:mesa_id>/eliminar", methods=["POST"])
def mesa_eliminar(mesa_id):
    mesa_model.eliminar_mesa(mesa_id)
    flash("Mesa eliminada.", "info")
    return redirect(url_for("admin.mesas"))


# ----------------------------------------------------------------- reservas
@admin_bp.route("/reservas")
def reservas():
    filtros = {
        "estado": request.args.get("estado", ""),
        "desde": request.args.get("desde", ""),
        "hasta": request.args.get("hasta", ""),
        "q": limpiar(request.args.get("q")),
    }
    return render_template(
        "admin/reservas/lista.html",
        reservas=reserva_model.listar_reservas(
            estado=filtros["estado"] or None,
            desde=filtros["desde"] or None,
            hasta=filtros["hasta"] or None,
            busqueda=filtros["q"] or None,
        ),
        estados=reserva_model.ESTADOS,
        filtros=filtros,
    )


@admin_bp.route("/reservas/<int:reserva_id>")
def reserva_detalle(reserva_id):
    reserva = reserva_model.obtener_reserva(reserva_id)
    if not reserva:
        flash("Reserva no encontrada.", "danger")
        return redirect(url_for("admin.reservas"))
    return render_template(
        "admin/reservas/detalle.html",
        reserva=reserva,
        detalle=reserva_model.obtener_detalle(reserva_id),
        estados=reserva_model.ESTADOS,
    )


@admin_bp.route("/reservas/nueva", methods=["GET", "POST"])
def reserva_nueva():
    clientes = usuario_model.listar_usuarios(rol="cliente")
    if request.method == "POST":
        datos, errores = validar_datos_reserva(request.form, permitir_pasado=True)
        usuario_id = parse_entero(request.form.get("usuario_id"), minimo=1)
        mesa_id = parse_entero(request.form.get("mesa_id"), minimo=1)
        estado = request.form.get("estado", "pendiente")
        if not usuario_id or not usuario_model.obtener_usuario(usuario_id):
            errores.append("Selecciona un cliente válido.")
        if estado not in reserva_model.ESTADOS:
            errores.append("Estado inválido.")

        if errores:
            for error in errores:
                flash(error, "danger")
        else:
            reserva_id = reserva_model.crear_reserva(
                usuario_id,
                datos["fecha"],
                datos["hora"],
                datos["personas"],
                notas=datos["notas"],
                mesa_id=mesa_id,
                estado=estado,
                items=leer_items_pedido(request.form),
            )
            flash("Reserva creada.", "success")
            return redirect(url_for("admin.reserva_detalle", reserva_id=reserva_id))

    return render_template(
        "admin/reservas/form.html",
        reserva={"estado": "pendiente", "personas": 2},
        seleccionados={},
        clientes=clientes,
        mesas=mesa_model.listar_mesas(solo_activas=True),
        platos=plato_model.listar_platos(solo_disponibles=True),
        estados=reserva_model.ESTADOS,
        accion="Crear",
    )


@admin_bp.route("/reservas/<int:reserva_id>/editar", methods=["GET", "POST"])
def reserva_editar(reserva_id):
    reserva = reserva_model.obtener_reserva(reserva_id)
    if not reserva:
        flash("Reserva no encontrada.", "danger")
        return redirect(url_for("admin.reservas"))

    if request.method == "POST":
        datos, errores = validar_datos_reserva(request.form, permitir_pasado=True)
        mesa_id = parse_entero(request.form.get("mesa_id"), minimo=1)
        estado = request.form.get("estado", reserva["estado"])
        if estado not in reserva_model.ESTADOS:
            errores.append("Estado inválido.")

        if errores:
            for error in errores:
                flash(error, "danger")
        else:
            reserva_model.actualizar_reserva(
                reserva_id,
                datos["fecha"],
                datos["hora"],
                datos["personas"],
                notas=datos["notas"],
                mesa_id=mesa_id,
                estado=estado,
                items=leer_items_pedido(request.form),
            )
            flash("Reserva actualizada.", "success")
            return redirect(url_for("admin.reserva_detalle", reserva_id=reserva_id))

    detalle = reserva_model.obtener_detalle(reserva_id)
    return render_template(
        "admin/reservas/form.html",
        reserva=reserva,
        seleccionados={d["plato_id"]: d["cantidad"] for d in detalle},
        clientes=usuario_model.listar_usuarios(rol="cliente"),
        mesas=mesa_model.listar_mesas(solo_activas=True),
        platos=plato_model.listar_platos(solo_disponibles=True),
        estados=reserva_model.ESTADOS,
        accion="Editar",
    )


@admin_bp.route("/reservas/<int:reserva_id>/estado", methods=["POST"])
def reserva_estado(reserva_id):
    estado = request.form.get("estado", "")
    if estado not in reserva_model.ESTADOS:
        flash("Estado inválido.", "danger")
    elif reserva_model.cambiar_estado(reserva_id, estado):
        flash(f"Reserva marcada como {estado}.", "success")
    else:
        flash("Reserva no encontrada.", "danger")
    return redirect(request.referrer or url_for("admin.reservas"))


@admin_bp.route("/reservas/<int:reserva_id>/eliminar", methods=["POST"])
def reserva_eliminar(reserva_id):
    reserva_model.eliminar_reserva(reserva_id)
    flash("Reserva eliminada.", "info")
    return redirect(url_for("admin.reservas"))
