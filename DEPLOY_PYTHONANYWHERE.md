# Guía de Despliegue en PythonAnywhere - Burzum Beer

Esta guía detalla los pasos necesarios para desplegar la aplicación completa (Backend FastAPI + Frontend integrado) en PythonAnywhere de forma permanente y accesible mediante un **único enlace**.

---

## Paso 1: Subir el proyecto a PythonAnywhere
1. Inicia sesión en tu cuenta de [PythonAnywhere](https://www.pythonanywhere.com/).
2. Abre una **Consola Bash** desde el panel de control.
3. Clona o sube tu repositorio (por ejemplo, desde GitHub):
   ```bash
   git clone <URL_DE_TU_REPOSITORIO> Burzum_Beer_Python
   cd Burzum_Beer_Python
   ```

---

## Paso 2: Crear el entorno virtual e instalar dependencias
En la misma consola Bash, ejecuta:
```bash
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r backend/requirements.txt
```

---

## Paso 3: Configurar la Aplicación Web (WSGI)
1. Ve a la pestaña **Web** en el panel superior de PythonAnywhere.
2. Haz clic en **Add a new web app**.
3. Selecciona **Manual configuration** y elige la versión de Python que instalaste (por ejemplo, **Python 3.10** o superior).
4. Una vez creada la app web, busca la sección **Code** y edita el archivo de configuración WSGI haciendo clic en el enlace (suele llamarse algo como `/var/www/tuusuario_pythonanywhere_com_wsgi.py`).
5. Reemplaza **todo** el contenido de ese archivo WSGI por el siguiente código para conectar tu FastAPI con WSGI usando `a2wsgi`:

```python
import sys
import os

# Añade la ruta de tu proyecto a Python
path = '/home/tuusuario/Burzum_Beer_Python'
if path not in sys.path:
    sys.path.append(path)

from wsgi_app import application
```
*(Asegúrate de cambiar `tuusuario` por tu nombre de usuario real en PythonAnywhere).*

---

## Paso 4: Configurar los archivos estáticos en PythonAnywhere
En la misma pestaña **Web**, baja hasta la sección **Static files**:
- **URL:** `/assets/`
- **Directory:** `/home/tuusuario/Burzum_Beer_Python/frontend/assets/`

---

## Paso 5: Inicializar la Base de Datos
Desde la consola Bash de PythonAnywhere, asegúrate de inicializar las tablas y datos semilla ejecutando:
```bash
source venv/bin/activate
python -c "from backend.app.database import engine, Base, SessionLocal; from backend.app import migrate, crud; Base.metadata.create_all(bind=engine); migrate.migrar_bd(engine); db=SessionLocal(); crud.seed_database(db); db.close()"
```

---

## Paso 6: Recargar y Disfrutar
1. Vuelve a la pestaña **Web** de PythonAnywhere y haz clic en el botón verde **Reload tuusuario.pythonanywhere.com**.
2. ¡Listo! Entra a tu enlace de PythonAnywhere (`https://tuusuario.pythonanywhere.com`) y verás toda la aplicación funcionando integrada en un solo link y ejecutándose permanentemente.

---

## Paso 7: Verificación tras la actualización visual

La interfaz usa el tema **WWII aviation / hangar** (gris acero, oliva militar y ámbar) y los siguientes assets locales en `frontend/assets/`:

| Asset | Uso |
| --- | --- |
| `hero-burzum.svg` | Ilustración principal del hangar y avión |
| `insignia.svg` | Escudo de escuadrón (header, reservas, footer) |
| `texture-noise.svg` | Grano metálico de fondo |
| `divider-rivets.svg` | Separador remachado entre secciones |

> Los assets se sirven por mismo origen (`/assets/...`), configurados en el **Paso 4** y montados también por FastAPI en `backend/app/main.py`. No se usan imágenes externas.

### Comprobación rápida desde la consola Bash de PythonAnywhere

```bash
BASE="https://tuusuario.pythonanywhere.com"
curl -fsS "$BASE/health"                         # {"status":"ok"}
curl -fsS "$BASE/api/productos" | head -c 200    # catálogo público SIN campo stock
curl -fsSI "$BASE/" | grep -i "200 OK"
for f in hero-burzum.svg insignia.svg texture-noise.svg divider-rivets.svg; do
  curl -fsSI "$BASE/assets/$f" | grep -i "200 OK"
done
```

### Comprobación en el navegador

1. Abre `https://tuusuario.pythonanywhere.com` (o recarga con `Ctrl+F5` para forzar caché).
2. Verifica que cargan la imagen del hangar, el escudo, la textura y el separador; abre **F12 → Network** y confirma que no hay errores 404 ni en consola.
3. Navega entre **La carta** y **Reservar**: la barra superior resalta la sección activa, el indicador de progreso avanza y los bloques aparecen con transición.
4. Filtra la carta, agrega un producto al carrito y comprueba el "bump" del contador y la animación de los botones.
5. Envía una reserva y/o pedido, consulta el estado por código, ingresa como `admin` / `burzum2026` y revisa las pestañas del panel (cola, mesas, reservas, inventario, usuarios).
6. Comprueba el diseño responsive (móvil: menú hamburguesa) y que con `prefers-reduced-motion` las animaciones se desactivan.

### Pruebas automatizadas locales

```bash
cd backend
python -m pytest -v
```

Las pruebas usan una BD SQLite temporal en memoria y **no modifican** `backend/burzum_beer.db`.
