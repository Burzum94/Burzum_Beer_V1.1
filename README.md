# Burzum Beer GastroPub

Sistema de gestión para el GastroPub **Burzum Beer**: catálogo y pedidos de clientes, reservas con aprobación, comandas de sala, inventario y cuentas del personal.

Identidad visual renovada: **hangar de aviación de la Segunda Guerra Mundial** — gris acero, verde oliva militar antiguo y ámbar de instrumentación, con texturas metálicas, remaches, animaciones de navegación y microinteracciones táctiles.

- **Backend (API REST)**: FastAPI + SQLAlchemy 2 + SQLite (persistencia real y migración automática).
- **Frontend web**: HTML5, CSS3 y JavaScript (Vanilla), sin dependencias de build. Assets propios en SVG: `frontend/assets/hero-burzum.svg` (escena de hangar y avión), `insignia.svg`, `texture-noise.svg` y `divider-rivets.svg`.
- **Interfaz**: reveal-on-scroll con `IntersectionObserver`, scroll-spy, barra de progreso, estados de carga en botones, modales animados y soporte de `prefers-reduced-motion`.
- **CLI legado (compatible)**: `main.py` usa la misma base de datos SQLite y conserva su funcionamiento.

## Estructura del proyecto

```text
Burzum_Beer_Python/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── database.py       # Conexión SQLAlchemy (SQLite) y PRAGMA foreign_keys=ON
│   │   ├── models_db.py      # Usuario, Sesion, Producto, Mesa, PedidoMesa, Reserva,
│   │   │                     # PedidoCliente, PedidoClienteItem
│   │   ├── migrate.py        # Migración idempotente de columnas nuevas (ALTER TABLE)
│   │   ├── schemas.py        # Esquemas Pydantic v2 (catálogo público sin stock)
│   │   ├── security.py       # PBKDF2-HMAC-SHA256 + tokens opacos hasheados
│   │   ├── auth.py           # Bearer, sesiones y dependencias por rol
│   │   ├── crud.py           # Lógica de negocio + seed_database()
│   │   └── main.py           # API FastAPI, CORS y endpoints
│   ├── tests/
│   │   ├── conftest.py       # BD SQLite en memoria por prueba (aislada de burzum_beer.db)
│   │   ├── test_inventario.py
│   │   ├── test_mesas.py
│   │   ├── test_api.py
│   │   ├── test_auth.py
│   │   ├── test_roles.py
│   │   ├── test_reservas.py
│   │   └── test_pedidos_cliente.py
│   ├── requirements.txt
│   └── burzum_beer.db        # Se crea/actualiza automáticamente al iniciar
├── frontend/
│   ├── index.html            # Estructura semántica + capas visuales del hangar
│   ├── styles.css            # Tema WWII (oliva/acero/ámbar), animaciones y responsive
│   ├── script.js             # Consume /api + UI/motion (reveal, scrollspy, modales)
│   └── assets/
│       ├── hero-burzum.svg   # Arte principal: hangar, avión, instrumentos
│       ├── insignia.svg      # Escudo de escuadrón
│       ├── texture-noise.svg # Grano metálico en tesela
│       └── divider-rivets.svg# Separador remachado de secciones
├── main.py                   # CLI (misma BD que la API)
├── entidades.py              # Entidades de dominio (usadas por el CLI)
├── gestores.py               # Adaptador CLI -> capa SQLAlchemy
├── README.md
└── .gitignore
```

> Los archivos `*_legacy.py` conservan el prototipo original solo como referencia histórica.

## Requisitos

- **Python 3.10+** (recomendado 3.11/3.12).
- **pip** (incluido con Python).
- Un navegador web moderno.
- (Opcional) **Live Server** de VS Code o cualquier servidor estático.

No se requiere base de datos externa: se usa **SQLite** y `backend/burzum_beer.db` se crea y migra automáticamente. No se añadieron dependencias de terceros nuevas.

## Paso a paso para ejecutar en cualquier computadora

### 1) Obtener el proyecto

```bash
git clone https://github.com/Burzum94/Burzum_Beer_V1.1
cd Burzum_Beer_V1.1
```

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

> Si PowerShell bloquea la activación: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

### 3) Instalar dependencias del backend

```bash
cd backend
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 4) Iniciar el servidor de la API

Desde `backend` (con el entorno virtual activo):

```bash
uvicorn app.main:app --reload
```

- API: `http://localhost:8000`
- Swagger: `http://localhost:8000/docs`
- Al arrancar crea tablas, aplica migraciones y carga datos semilla solo si las tablas están vacías.

### 5) Abrir el frontend web

El frontend es estático y apunta a `http://localhost:8000/api`.

**Opción A (recomendada) — Live Server:** clic derecho sobre `frontend/index.html` → **“Open with Live Server”**.

**Opción B — servidor estático con Python:**
```bash
cd frontend
python -m http.server 5500
```
Abre `http://localhost:5500`.

**Opción C** — doble clic en `frontend/index.html`.

### 6) (Opcional) Usar el CLI por consola

Desde la raíz del proyecto: `python main.py`. Comparte BD con la API; los cambios son aditivos y no rompen el CLI.

### 7) (Opcional) Ejecutar la suite de pruebas

```bash
cd backend
python -m pytest -v
```

Las pruebas usan una BD SQLite en memoria por test y **no modifican** `backend/burzum_beer.db`.

## Cuentas iniciales y variables de entorno

La primera vez que se inicializa la BD (si la tabla `usuarios` está vacía) se crean dos cuentas con contraseñas hasheadas con PBKDF2-HMAC-SHA256:

| Usuario | Contraseña | Rol |
|---|---|---|
| `admin` | `burzum2026` | `admin` |
| `mesero` | `burzum2026` | `mesero` |

Se pueden personalizar antes del primer arranque mediante variables de entorno:

```powershell
$env:ADMIN_USER = "jefe"
$env:ADMIN_PASSWORD = "claveLarga"
$env:MESERO_USER = "camarero"
$env:MESERO_PASSWORD = "otraClave"
$env:DATABASE_URL = "sqlite:///C:/ruta/otra_bd.db"
```

El login (`POST /api/auth/login`) devuelve un token Bearer con vigencia de 8 horas. El token se guarda en `localStorage` y se revoca con `POST /api/auth/logout` (también se desecha automáticamente si expira). El admin puede crear más cuentas desde la pestaña «Usuarios».

## Permisos por rol

| Acción | Cliente (sin sesión) | Mesero | Admin |
|---|:---:|:---:|:---:|
| Ver catálogo (sin cifras de stock) | ✅ | ✅ | ✅ |
| Consultar stock (`GET /api/stock`, cola / inventario) | ❌ | ✅ (solo lectura) | ✅ |
| Reponer stock / inventario | ❌ | ❌ | ✅ |
| Armar carrito y enviar pedido | ✅ | — | — |
| Consultar estado de pedido o reserva por código | ✅ | ✅ | ✅ |
| **Reservar una mesa** (`POST /api/reservas`) | ✅ | ❌ `403` | ❌ `403` |
| Tomar pedidos de la cola / comandas a mesa | ❌ | ✅ | ✅ |
| Habilitar/deshabilitar mesa y cerrar cuenta con total | ❌ | ✅ | ✅ |
| Aprobar o rechazar reservas | ❌ | ✅ | ✅ |
| Gestionar usuarios | ❌ | ❌ | ✅ |

**Privacidad de stock:** `GET /api/productos` y `GET /api/productos/{id}` nunca incluyen el campo `stock`. Si el cliente pide más de lo disponible, recibe `400` con `No hay suficiente stock para '<nombre>'.` **sin revelar la cantidad disponible**. El precio y el total siempre se calculan en el servidor, y el stock se descuenta de forma atómica al enviar el pedido; cancelar un pedido devuelve el stock.

**Carrito del cliente:** persiste en `localStorage` y se muestra como un ticket; no muestra existencias. El mesero consulta existencias únicamente en la «Cola de pedidos» (`GET /api/stock`), sin controles de reposición.

## Endpoints principales

**Auth**
- `POST /api/auth/login` — usuario y contraseña → token Bearer
- `POST /api/auth/logout` — revoca la sesión ( Bearer )
- `GET /api/auth/me` — usuario autenticado (personal)
- `GET /api/auth/usuarios`, `POST /api/auth/usuarios` — solo admin

**Catálogo e inventario**
- `GET /api/productos` — catálogo público sin stock
- `GET /api/productos/{id}` — detalle público sin stock
- `GET /api/stock` — stock para mesero y admin ( Bearer )
- `POST /api/productos/{id}/reponer` — reponer (`{"cantidad": <n>}`), solo admin

**Mesas y comandas (mesero / admin)**
- `GET /api/mesas`, `GET /api/mesas/libres`
- `POST /api/mesas/{id}/ocupar`
- `POST /api/mesas/{id}/pedidos` — `{"id_producto": <id>, "cantidad": <n>}`
- `POST /api/mesas/{id}/liberar` — calcula total, borra comanda y libera mesa

**Pedidos del carrito**
- `POST /api/pedidos-cliente` — exclusivo de clientes; valida y descuenta stock
- `GET /api/pedidos-cliente` — cola para personal
- `GET /api/pedidos-cliente/{codigo}` — consulta pública de estado
- `PATCH /api/pedidos-cliente/{id}/estado` — `en_preparacion`, `entregado`, `cancelado` (personal)

**Reservas**
- `POST /api/reservas` — exclusivo de clientes; crea en estado `pendiente`
- `GET /api/reservas` — listado para personal (filtros `estado`, `fecha`)
- `GET /api/reservas/{codigo}` — consulta pública de estado
- `PATCH /api/reservas/{id}/estado` — `aceptada` o `rechazada` (mesero / admin), con control de conflicto de mesa + fecha + hora

## Solución de problemas

- **`ModuleNotFoundError: No module named 'fastapi'`**: activa el venv y ejecuta `python -m pip install -r backend/requirements.txt`.
- **El frontend muestra “No se pudo conectar con la API”**: verifica que el backend esté corriendo en `http://localhost:8000` y que no haya otro proceso en ese puerto.
- **Puerto 8000 ocupado**: `uvicorn app.main:app --reload --port 8001` y cambia `API_BASE` en `frontend/script.js`.
- **Resetear la base de datos**: detén el servidor, borra `backend/burzum_beer.db` y vuelve a iniciar; el seed se regenerará solo.
- **PowerShell no permite activar el venv**: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

## Autor

Creado por **BURZUM** — lizcanogonzalo2010@gmail.com
