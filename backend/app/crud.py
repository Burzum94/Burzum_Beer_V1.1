"""Operaciones de acceso a datos (CRUD / lógica de negocio sobre BD)."""

from __future__ import annotations

import os
from typing import List, Optional

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from . import models_db, schemas
from .auth import ahora_utc, DURACION_SESION
from .security import generar_token, hash_password, hash_token, verify_password

# ---------------------------------------------------------------------------
# Datos semilla
# ---------------------------------------------------------------------------

PRODUCTOS_SEMILLA = [
    {
        "id_producto": 1,
        "nombre": "Spitfire",
        "precio": 0.03,
        "categoria": "Cerveza_Artesanal",
        "stock": 50000.0,
    },
    {
        "id_producto": 2,
        "nombre": "B-17 Heavy Stout",
        "precio": 0.035,
        "categoria": "Cerveza_Artesanal",
        "stock": 30000.0,
    },
    {
        "id_producto": 3,
        "nombre": "P-51 Mustang",
        "precio": 0.04,
        "categoria": "Cerveza_Artesanal",
        "stock": 20000.0,
    },
    {
        "id_producto": 4,
        "nombre": "Alitas del Comando (8 pcs)",
        "precio": 18.0,
        "categoria": "Comida",
        "stock": 20.0,
    },
    {
        "id_producto": 5,
        "nombre": "Hamburguesa Taskita",
        "precio": 22.0,
        "categoria": "Comida",
        "stock": 15.0,
    },
]

MESAS_SEMILLA = [
    {"id_mesa": 1, "capacidad": 4, "ocupada": False},
    {"id_mesa": 2, "capacidad": 2, "ocupada": False},
    {"id_mesa": 3, "capacidad": 6, "ocupada": False},
    {"id_mesa": 4, "capacidad": 4, "ocupada": False},
]

ESTADOS_RESERVA = {"pendiente", "aceptada", "rechazada"}
ESTADOS_PEDIDO_CLIENTE = {"pendiente", "en_preparacion", "entregado", "cancelado"}
TRANSICIONES_PEDIDO_CLIENTE = {
    "pendiente": {"en_preparacion", "cancelado"},
    "en_preparacion": {"entregado", "cancelado"},
}


def _count(db: Session, model) -> int:
    """Retorna el número de filas de una tabla."""
    return int(db.scalar(select(func.count()).select_from(model)) or 0)


def seed_database(db: Session) -> None:
    """Carga productos, mesas y cuentas iniciales solo si las tablas están vacías."""
    if _count(db, models_db.Producto) == 0:
        for data in PRODUCTOS_SEMILLA:
            db.add(models_db.Producto(**data))
        db.commit()

    if _count(db, models_db.Mesa) == 0:
        for data in MESAS_SEMILLA:
            db.add(models_db.Mesa(**data))
        db.commit()

    if _count(db, models_db.Usuario) == 0:
        cuentas = [
            (
                os.getenv("ADMIN_USER", "admin"),
                os.getenv("ADMIN_PASSWORD", "burzum2026"),
                "admin",
            ),
            (
                os.getenv("MESERO_USER", "mesero"),
                os.getenv("MESERO_PASSWORD", "burzum2026"),
                "mesero",
            ),
        ]
        vistos: set[str] = set()
        for username, password, rol in cuentas:
            if username in vistos:
                continue
            vistos.add(username)
            db.add(
                models_db.Usuario(
                    username=username,
                    password_hash=hash_password(password),
                    rol=rol,
                    activo=True,
                )
            )
        db.commit()


# ---------------------------------------------------------------------------
# Autenticación y usuarios
# ---------------------------------------------------------------------------


def autenticar_usuario(db: Session, username: str, password: str) -> models_db.Usuario:
    """Valida credenciales y devuelve el usuario activo, o lanza ValueError."""
    usuario = db.scalar(
        select(models_db.Usuario).where(models_db.Usuario.username == username)
    )
    if usuario is None or not usuario.activo or not verify_password(password, usuario.password_hash):
        raise ValueError("Usuario o contraseña incorrectos.")
    return usuario


def crear_sesion(db: Session, usuario: models_db.Usuario) -> str:
    """Crea una sesión con vencimiento y retorna el token en texto plano."""
    token = generar_token()
    db.add(
        models_db.Sesion(
            token_hash=hash_token(token),
            id_usuario=usuario.id_usuario,
            expira_en=ahora_utc() + DURACION_SESION,
        )
    )
    db.commit()
    return token


def revocar_sesion(db: Session, token: str) -> None:
    """Elimina la sesión asociada al token (logout)."""
    sesion = db.scalar(
        select(models_db.Sesion).where(models_db.Sesion.token_hash == hash_token(token))
    )
    if sesion is not None:
        db.delete(sesion)
        db.commit()


def listar_usuarios(db: Session) -> List[models_db.Usuario]:
    return list(db.scalars(select(models_db.Usuario).order_by(models_db.Usuario.id_usuario)).all())


def crear_usuario(db: Session, data: schemas.UsuarioCreate) -> models_db.Usuario:
    """Da de alta un usuario del personal (el admin decide el rol)."""
    existente = db.scalar(
        select(models_db.Usuario).where(models_db.Usuario.username == data.username)
    )
    if existente is not None:
        raise ValueError(f"Ya existe un usuario con el nombre '{data.username}'.")
    usuario = models_db.Usuario(
        username=data.username,
        password_hash=hash_password(data.password),
        rol=data.rol,
        activo=True,
    )
    db.add(usuario)
    db.commit()
    db.refresh(usuario)
    return usuario


# ---------------------------------------------------------------------------
# Productos
# ---------------------------------------------------------------------------


def listar_productos(db: Session) -> List[models_db.Producto]:
    return list(db.scalars(select(models_db.Producto).order_by(models_db.Producto.id_producto)).all())


def obtener_producto(db: Session, producto_id: int) -> models_db.Producto | None:
    return db.get(models_db.Producto, producto_id)


def reponer_stock(db: Session, producto_id: int, cantidad: float) -> models_db.Producto:
    producto = obtener_producto(db, producto_id)
    if producto is None:
        raise LookupError(f"No existe ningún producto con ID {producto_id}.")
    if cantidad <= 0:
        raise ValueError("La cantidad a reponer debe ser mayor que cero.")
    producto.stock = float(producto.stock) + float(cantidad)
    db.commit()
    db.refresh(producto)
    return producto


# ---------------------------------------------------------------------------
# Mesas
# ---------------------------------------------------------------------------


def listar_mesas(db: Session) -> List[models_db.Mesa]:
    return list(db.scalars(select(models_db.Mesa).order_by(models_db.Mesa.id_mesa)).all())


def obtener_mesa(db: Session, mesa_id: int) -> models_db.Mesa | None:
    return db.get(models_db.Mesa, mesa_id)


def listar_mesas_libres(db: Session) -> List[models_db.Mesa]:
    return list(
        db.scalars(
            select(models_db.Mesa)
            .where(models_db.Mesa.ocupada.is_(False))
            .order_by(models_db.Mesa.id_mesa)
        ).all()
    )


def ocupar_mesa(db: Session, mesa_id: int) -> models_db.Mesa:
    mesa = obtener_mesa(db, mesa_id)
    if mesa is None:
        raise LookupError(f"No existe la mesa con ID {mesa_id}.")
    if mesa.ocupada:
        raise ValueError(f"La mesa {mesa_id} ya está ocupada.")
    mesa.ocupada = True
    db.commit()
    db.refresh(mesa)
    return mesa


def agregar_pedido_a_mesa(
    db: Session, mesa_id: int, pedido: schemas.PedidoCreate
) -> tuple[models_db.PedidoMesa, float]:
    """Valida mesa/producto/stock, descuenta stock y registra el pedido.

    Retorna (pedido_creado, stock_restante). El mensaje de error no revela el
    stock disponible para no filtrar información al cliente.
    """
    mesa = obtener_mesa(db, mesa_id)
    if mesa is None:
        raise LookupError(f"No existe la mesa con ID {mesa_id}.")
    if not mesa.ocupada:
        raise ValueError(f"La mesa {mesa_id} está libre. Debe ocuparla antes de agregar pedidos.")

    producto = obtener_producto(db, pedido.id_producto)
    if producto is None:
        raise LookupError(f"No existe ningún producto con ID {pedido.id_producto}.")

    cantidad = float(pedido.cantidad)
    if cantidad <= 0:
        raise ValueError("La cantidad debe ser mayor que cero.")
    if float(producto.stock) < cantidad:
        raise ValueError(f"No hay suficiente stock para '{producto.nombre}'.")

    # Descuento de stock y registro del pedido en la misma transacción.
    producto.stock = float(producto.stock) - cantidad
    subtotal = float(producto.precio) * cantidad
    nuevo_pedido = models_db.PedidoMesa(
        id_mesa=mesa.id_mesa,
        id_producto=producto.id_producto,
        nombre_producto=producto.nombre,
        cantidad=cantidad,
        subtotal=subtotal,
    )
    db.add(nuevo_pedido)
    db.commit()
    db.refresh(nuevo_pedido)
    db.refresh(producto)
    return nuevo_pedido, float(producto.stock)


def liberar_mesa(db: Session, mesa_id: int) -> tuple[models_db.Mesa, list[models_db.PedidoMesa], float]:
    """Calcula total, limpia la comanda y libera la mesa.

    Retorna (mesa, consumos, total).
    """
    mesa = obtener_mesa(db, mesa_id)
    if mesa is None:
        raise LookupError(f"No existe la mesa con ID {mesa_id}.")
    if not mesa.ocupada:
        raise ValueError(f"La mesa {mesa_id} ya está libre.")

    consumos = list(
        db.scalars(
            select(models_db.PedidoMesa).where(models_db.PedidoMesa.id_mesa == mesa_id)
        ).all()
    )
    total = sum(float(item.subtotal) for item in consumos)

    # Eliminar comanda activa y liberar mesa.
    for item in consumos:
        db.delete(item)
    mesa.ocupada = False
    db.commit()
    db.refresh(mesa)
    return mesa, consumos, float(total)


# ---------------------------------------------------------------------------
# Reservas
# ---------------------------------------------------------------------------


def crear_reserva(db: Session, data: schemas.ReservaCreate) -> models_db.Reserva:
    """Registra una reserva de cliente siempre en estado 'pendiente'."""
    if data.id_mesa is not None and obtener_mesa(db, data.id_mesa) is None:
        raise LookupError(f"No existe la mesa con ID {data.id_mesa}.")

    payload = data.model_dump()
    payload["estado"] = "pendiente"
    payload["creado_en"] = ahora_utc()
    reserva = models_db.Reserva(**payload)
    db.add(reserva)
    db.flush()
    reserva.codigo = f"RV-{reserva.id_reserva:04d}"
    db.commit()
    db.refresh(reserva)
    return reserva


def listar_reservas(
    db: Session,
    estado: Optional[str] = None,
    fecha: Optional[str] = None,
) -> List[models_db.Reserva]:
    stmt = select(models_db.Reserva)
    if estado:
        stmt = stmt.where(models_db.Reserva.estado == estado)
    if fecha:
        stmt = stmt.where(models_db.Reserva.fecha == fecha)
    stmt = stmt.order_by(models_db.Reserva.id_reserva.desc())
    return list(db.scalars(stmt).all())


def obtener_reserva(db: Session, reserva_id: int) -> models_db.Reserva | None:
    return db.get(models_db.Reserva, reserva_id)


def obtener_reserva_por_codigo(db: Session, codigo: str) -> models_db.Reserva | None:
    return db.scalar(select(models_db.Reserva).where(models_db.Reserva.codigo == codigo))


def actualizar_estado_reserva(
    db: Session, reserva_id: int, estado: str, motivo: Optional[str] = None
) -> models_db.Reserva:
    """Aprueba o rechaza una reserva pendiente (personal autorizado)."""
    if estado not in {"aceptada", "rechazada"}:
        raise ValueError("Estado de reserva no válido.")
    reserva = obtener_reserva(db, reserva_id)
    if reserva is None:
        raise LookupError(f"No existe la reserva con ID {reserva_id}.")
    if reserva.estado != "pendiente":
        raise ValueError("La reserva ya fue resuelta.")

    if estado == "aceptada" and reserva.id_mesa is not None:
        conflictiva = db.scalar(
            select(models_db.Reserva).where(
                models_db.Reserva.id_mesa == reserva.id_mesa,
                models_db.Reserva.fecha == reserva.fecha,
                models_db.Reserva.hora == reserva.hora,
                models_db.Reserva.estado == "aceptada",
                models_db.Reserva.id_reserva != reserva.id_reserva,
            )
        )
        if conflictiva is not None:
            raise ValueError("La mesa ya está reservada en esa fecha y hora.")

    reserva.estado = estado
    reserva.motivo_rechazo = motivo if estado == "rechazada" else None
    reserva.resuelto_en = ahora_utc()
    db.commit()
    db.refresh(reserva)
    return reserva


# ---------------------------------------------------------------------------
# Pedidos del carrito del cliente
# ---------------------------------------------------------------------------


def crear_pedido_cliente(
    db: Session, data: schemas.PedidoClienteCreate
) -> models_db.PedidoCliente:
    """Valida stock de todos los ítems y lo descuenta en una sola transacción.

    El precio se toma siempre de la BD. Si falta stock se lanza ValueError con un
    mensaje que NO revela la cantidad disponible.
    """
    if data.id_mesa is not None and obtener_mesa(db, data.id_mesa) is None:
        raise LookupError(f"No existe la mesa con ID {data.id_mesa}.")

    # Paso 1: validar productos y stock sin mutar nada.
    lineas: list[tuple[models_db.Producto, float, float]] = []
    for item in data.items:
        producto = obtener_producto(db, item.id_producto)
        if producto is None:
            raise LookupError(f"No existe ningún producto con ID {item.id_producto}.")
        cantidad = float(item.cantidad)
        if cantidad <= 0:
            raise ValueError("La cantidad debe ser mayor que cero.")
        if float(producto.stock) < cantidad:
            raise ValueError(f"No hay suficiente stock para '{producto.nombre}'.")
        lineas.append((producto, cantidad, float(producto.precio) * cantidad))

    # Paso 2: descontar stock y registrar el pedido de forma atómica.
    try:
        pedido = models_db.PedidoCliente(
            codigo="PENDIENTE",
            id_mesa=data.id_mesa,
            nombre_cliente=data.nombre_cliente,
            notas=data.notas,
            estado="pendiente",
            total=sum(subtotal for _, _, subtotal in lineas),
            creado_en=ahora_utc(),
        )
        db.add(pedido)
        for producto, cantidad, subtotal in lineas:
            producto.stock = float(producto.stock) - cantidad
            pedido.items.append(
                models_db.PedidoClienteItem(
                    id_producto=producto.id_producto,
                    nombre_producto=producto.nombre,
                    cantidad=cantidad,
                    precio_unitario=float(producto.precio),
                    subtotal=subtotal,
                )
            )
        db.flush()
        pedido.codigo = f"PC-{pedido.id_pedido_cliente:04d}"
        db.commit()
        db.refresh(pedido)
        return pedido
    except Exception:
        db.rollback()
        raise


def listar_pedidos_cliente(
    db: Session, estado: Optional[str] = None
) -> List[models_db.PedidoCliente]:
    stmt = select(models_db.PedidoCliente)
    if estado:
        stmt = stmt.where(models_db.PedidoCliente.estado == estado)
    stmt = stmt.order_by(models_db.PedidoCliente.id_pedido_cliente.desc())
    return list(db.scalars(stmt).all())


def obtener_pedido_cliente(db: Session, pedido_id: int) -> models_db.PedidoCliente | None:
    return db.get(models_db.PedidoCliente, pedido_id)


def obtener_pedido_cliente_por_codigo(
    db: Session, codigo: str
) -> models_db.PedidoCliente | None:
    return db.scalar(
        select(models_db.PedidoCliente).where(models_db.PedidoCliente.codigo == codigo)
    )


def actualizar_estado_pedido_cliente(
    db: Session,
    pedido_id: int,
    estado: str,
    id_usuario: Optional[int] = None,
) -> models_db.PedidoCliente:
    """Avanza el estado de un pedido; cancelar devuelve el stock descontado."""
    pedido = obtener_pedido_cliente(db, pedido_id)
    if pedido is None:
        raise LookupError(f"No existe el pedido con ID {pedido_id}.")
    permitidos = TRANSICIONES_PEDIDO_CLIENTE.get(pedido.estado, set())
    if estado not in permitidos:
        raise ValueError(f"No se puede cambiar el pedido de '{pedido.estado}' a '{estado}'.")

    if estado == "cancelado":
        for item in pedido.items:
            producto = obtener_producto(db, item.id_producto)
            if producto is not None:
                producto.stock = float(producto.stock) + float(item.cantidad)

    pedido.estado = estado
    pedido.resuelto_en = ahora_utc()
    pedido.id_usuario_atencion = id_usuario
    db.commit()
    db.refresh(pedido)
    return pedido
