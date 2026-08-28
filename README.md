# El Restaurante de Mamá — Sistema de citas

Aplicación web para reservar mesa y pre-ordenar platos en el restaurante, con dos roles
(**administrador** y **cliente**), catálogo con imágenes y módulo de reportes en PDF.

- **Backend:** Python 3.10+ / Flask
- **Base de datos:** MySQL 5.7+ o MariaDB 10.4+ (XAMPP funciona sin cambios)
- **Frontend:** Jinja2 + Bootstrap 5 + Bootstrap Icons
- **Reportes:** ReportLab

---

## 1. Requisitos

- Python 3.10 o superior
- MySQL/MariaDB en ejecución (por ejemplo, el que trae XAMPP)

## 2. Instalación

```bash
# 1) Dependencias
python -m venv .venv
# Windows:  .venv\Scripts\activate
source .venv/bin/activate
pip install -r requirements.txt

# 2) Configuración
cp .env.example .env      # Windows: copy .env.example .env
```

Edita `.env` con los datos de tu MySQL. Con XAMPP los valores por defecto suelen servir
(`root` sin contraseña). **Cambia `SECRET_KEY`** antes de publicar la app.

## 3. Base de datos

Importa el esquema y, opcionalmente, los datos de demostración:

```bash
mysql -u root -p < database/schema.sql
mysql -u root -p < database/seed.sql
```

También puedes importar ambos archivos desde phpMyAdmin (pestaña *Importar*), en ese orden.

> `schema.sql` borra y recrea las tablas: no lo ejecutes sobre una base con datos reales.

## 4. Ejecutar

```bash
python app.py
```

La app queda en <http://localhost:5000>.

### Credenciales de demostración (`seed.sql`)

| Rol      | Correo                        | Contraseña   |
|----------|-------------------------------|--------------|
| Admin    | `admin@restaurantedemama.com` | `admin123`   |
| Cliente  | `cliente@correo.com`          | `cliente123` |

Cámbialas de inmediato desde el panel. El registro público **siempre** crea clientes;
los administradores solo se crean desde *Usuarios* en el panel de administración.

---

## 5. Funcionalidad

### Cliente
- Registro e inicio de sesión (contraseñas con hash PBKDF2-SHA256).
- Catálogo de platos con imágenes, búsqueda y filtro por categoría.
- Agendar cita eligiendo fecha, hora, número de personas y pre-orden de platos
  (el total se calcula en vivo y se guarda en la reserva).
- Ver, modificar y cancelar sus citas pendientes o confirmadas.
- Descargar el comprobante de la cita en PDF.
- Editar su perfil y cambiar su contraseña.

### Administrador
- Dashboard con métricas, citas pendientes y platos más pedidos.
- CRUD de **usuarios** (incluye asignar rol y activar/desactivar cuentas).
- CRUD de **categorías**, **platos** (con subida y reemplazo de imagen) y **mesas**.
- CRUD de **reservas** y cambio de estado (pendiente, confirmada, cancelada, completada).
- Reportes PDF: reservas (con filtros de fecha y estado), catálogo con imágenes,
  platos más pedidos, clientes y comprobante individual de reserva.

### Reglas de negocio
- Un cliente no puede tener dos citas activas a la misma fecha y hora.
- Las citas del cliente no pueden agendarse en el pasado; el horario es configurable
  (`RESERVA_HORA_APERTURA` / `RESERVA_HORA_CIERRE`, por defecto 11:00–22:00).
- La mesa se asigna automáticamente entre las libres con capacidad suficiente.
- Siempre debe quedar al menos un administrador activo, y nadie puede borrar su propia cuenta.
- No se elimina un plato que ya aparece en reservas (se marca como no disponible),
  ni una categoría que tenga platos.

---

## 6. Estructura

```
app.py                 Factory de Flask, filtros, manejadores de error
config.py              Configuración leída desde .env
database/
  db.py                Pool de conexiones y helpers de consulta
  schema.sql           Esquema relacional
  seed.sql             Datos de demostración
models/                Acceso a datos por entidad
routes/                Blueprints: public, auth, admin, cliente, reportes
utils/
  decorators.py        login_requerido / admin_requerido / cliente_requerido
  uploads.py           Guardado seguro de imágenes
  validators.py        Validación de formularios
  pdf.py               Generación de reportes con ReportLab
templates/             Vistas Jinja2 (base + macros reutilizables)
static/
  css, js              Estilos y scripts
  img/catalogo         Imágenes de ejemplo del catálogo
  uploads/platos       Imágenes subidas desde el panel
```

## 7. Notas técnicas

- Las imágenes se guardan en `static/uploads/platos` con nombre saneado + sufijo aleatorio;
  se aceptan PNG, JPG, GIF y WEBP hasta 4 MB.
- Las consultas usan siempre parámetros (`%s`), nunca interpolación de cadenas.
- Las reservas y su detalle se escriben en una sola transacción.
- Para producción, sirve la app con un servidor WSGI (por ejemplo `waitress` o `gunicorn`)
  y define `FLASK_DEBUG=0` y una `SECRET_KEY` propia.
