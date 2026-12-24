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
