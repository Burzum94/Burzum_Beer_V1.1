# Burzum Beer GastroPub

Sistema de gestión para el GastroPub **Burzum Beer**. El proyecto incluye:

- **Backend (API REST)**: FastAPI + SQLAlchemy 2.0 + SQLite (persistencia real).
- **Frontend web**: HTML5, CSS3 y JavaScript (Vanilla) que consume la API.
- **CLI legado (compatible)**: el menú original por consola (`main.py`) ahora usa la misma base de datos SQLite que la API.

## Estructura del proyecto

```text
Burzum_Beer_Python/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── database.py       # Conexión SQLAlchemy (SQLite por defecto) y PRAGMA foreign_keys=ON
│   │   ├── models_db.py      # Modelos ORM: Producto, Mesa, PedidoMesa, Reserva
│   │   ├── schemas.py        # Esquemas Pydantic v2 (request/response)
│   │   ├── crud.py           # Lógica de negocio + seed_database()
│   │   └── main.py           # API FastAPI, CORS y endpoints
│   ├── tests/
│   │   ├── conftest.py       # Fixture BD SQLite en memoria (por prueba)
│   │   ├── test_inventario.py
│   │   ├── test_mesas.py
│   │   └── test_api.py
│   ├── requirements.txt
│   └── burzum_beer.db        # (se genera automáticamente al iniciar el backend)
├── frontend/
│   ├── index.html
│   ├── styles.css
│   └── script.js             # Consume la API en http://localhost:8000/api
├── main.py                   # CLI (usa la misma BD que la API)
├── entidades.py              # Entidades de dominio (usadas por el CLI)
├── gestores.py               # Adaptador CLI -> capa SQLAlchemy (compatibilidad)
├── README.md
└── .gitignore
```

> Nota: los archivos `*_legacy.py` conservan el prototipo original solo como referencia histórica.

## Requisitos

- **Python 3.10+** (recomendado 3.11/3.12). Verifica con `python --version`.
- **pip** (incluido con Python).
- Un navegador web moderno.
- (Opcional, para servir el frontend) la extensión **Live Server** de VS Code, o cualquier servidor estático.

No se requiere instalar ninguna base de datos externa: el proyecto usa **SQLite** y crea el archivo `backend/burzum_beer.db` automáticamente.

## Paso a paso para ejecutar en cualquier computadora

### 1) Obtener el proyecto

Clona el repositorio o copia la carpeta del proyecto a la máquina:

```bash
git clone <URL_DEL_REPOSITORIO>
cd Burzum_Beer_Python
```

(Si recibiste la carpeta comprimida, descomprímela y abre una terminal dentro de `Burzum_Beer_Python`).

### 2) Crear y activar un entorno virtual (recomendado)

**Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**Windows (CMD):**
```bat
python -m venv .venv
.\.venv\Scripts\activate.bat
```

**macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

> Si PowerShell bloquea la activación, ejecuta una sola vez: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` y vuelve a activar.

### 3) Instalar dependencias del backend

```bash
cd backend
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Esto instala: `fastapi`, `uvicorn`, `sqlalchemy`, `pydantic`, `pytest`, `httpx`.

### 4) Iniciar el servidor de la API

Desde la carpeta `backend` (con el entorno virtual activo):

```bash
uvicorn app.main:app --reload
```

- API disponible en: `http://localhost:8000`
- Documentación interactiva (Swagger): `http://localhost:8000/docs`
- Al iniciar, se crean las tablas y se cargan los datos iniciales (productos y mesas) automáticamente si la BD está vacía.

> Deja esta terminal abierta mientras usas la aplicación.

### 5) Abrir el frontend web

El frontend es estático y se conecta a `http://localhost:8000/api`.

**Opción A (recomendada) — VS Code + Live Server:**
1. Abre la carpeta del proyecto en VS Code.
2. Instala la extensión “Live Server” (si no la tienes).
3. Clic derecho sobre `frontend/index.html` → **“Open with Live Server”**.
4. Se abrirá en el navegador (normalmente `http://127.0.0.1:5500/frontend/index.html` o `http://localhost:5500`).

**Opción B — servidor estático con Python (sin extensiones):**
En una **segunda terminal** (en la raíz del proyecto):
```bash
cd frontend
python -m http.server 5500
```
Luego abre en el navegador: `http://localhost:5500`.

**Opción C — abrir el archivo directamente:**
Haz doble clic en `frontend/index.html`. (Funciona en la mayoría de los casos; si el navegador restringe el origen, usa la opción A o B).

### 6) (Opcional) Usar el CLI por consola

El CLI original sigue funcionando y comparte la misma base de datos que la API/web.
En otra terminal, desde la **raíz** del proyecto (con el venv activo):

```bash
python main.py
```

### 7) (Opcional) Ejecutar la suite de pruebas

Desde la carpeta `backend`:

```bash
cd backend
pytest
```

Las pruebas usan una base de datos SQLite en memoria, son independientes y no modifican `burzum_beer.db`.

## Endpoints principales

- `GET  /api/productos` — listar productos
- `GET  /api/productos/{id}` — detalle de producto
- `POST /api/productos/{id}/reponer` — reponer stock (`{"cantidad": <n>}`)
- `GET  /api/mesas` — listar mesas
- `GET  /api/mesas/libres` — mesas disponibles
- `POST /api/mesas/{id}/ocupar` — ocupar mesa
- `POST /api/mesas/{id}/pedidos` — agregar pedido (`{"id_producto": <id>, "cantidad": <n>}`)
- `POST /api/mesas/{id}/liberar` — cerrar cuenta y liberar mesa
- `POST /api/reservas` — crear reserva

## Solución de problemas

- **`ModuleNotFoundError: No module named 'fastapi'`**: activa el entorno virtual y ejecuta `python -m pip install -r backend/requirements.txt`.
- **El frontend muestra “No se pudo conectar con la API”**: verifica que el backend esté corriendo en `http://localhost:8000` (paso 4) y que no haya otro proceso usando el puerto 8000.
- **Puerto 8000 ocupado**: inicia en otro puerto `uvicorn app.main:app --reload --port 8001` y cambia `API_BASE` en `frontend/script.js`.
- **Resetear la base de datos**: detén el servidor, borra `backend/burzum_beer.db` y vuelve a iniciar; el seed se regenerará solo.
- **PowerShell no permite activar el venv**: ejecuta `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

## Autor

Creado por **BURZUM** — lizcanogonzalo2010@gmail.com
