from typing import Dict, List, Any

"""Creamos la clase Producto que representa un producto en el sistema de inventario"""

class Producto:
    def __init__(self, id_producto: int, nombre: str, precio: float, categoria: str, stock: float):
        self.id_producto = id_producto
        self.nombre = nombre
        self.precio = precio
        self.categoria = categoria
        self.stock = stock

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id_producto,
            "nombre": self.nombre,
            "precio": self.precio,
            "categoria": self.categoria,
            "stock": self.stock
        }
    
    def hay_stock_suficiente(self, cantidad: float) -> bool:
        """Verifica si el stock actual cubre la cantidad solicitada."""
        return cantidad > 0 and self.stock >= cantidad

    def descontar_stock(self, cantidad: float) -> None:
        """Descuenta la cantidad del stock si hay suficiente."""
        if not self.hay_stock_suficiente(cantidad):
            raise ValueError("No hay suficiente stock para la cantidad solicitada.")
        self.stock -= cantidad

    def reponer_stock(self, cantidad: float) -> None:
        """Añade unidades al stock actual."""
        if cantidad <= 0:
            raise ValueError("La cantidad a reponer debe ser mayor que cero.")
        self.stock += cantidad

    def __repr__(self) -> str:
        return f"<Producto #{self.id_producto} {self.nombre} (${self.precio:.2f}) - Stock: {self.stock}>"


"""Ahora vamos a crear la clase mesa, para evaluar si está libre u ocupada"""

class Mesa:
    def __init__(self, id_mesa: int, capacidad: int):
        self.id_mesa = id_mesa
        self.capacidad = capacidad
        self.ocupada = False
        self.consumo: List[Dict[str, Any]] = []

    """Marca la mesa como ocupada si no lo está, en caso de estar ocupada, imprime la mesa ya está ocupada"""
    def ocupar(self) -> None:
        if not self.ocupada:
            self.ocupada = True
        else:
            raise ValueError("La mesa ya está ocupada.")

    """Libera la mesa si está ocupada, en caso de estar libre, imprime la mesa ya está libre"""
    def liberar(self) -> None:
        if self.ocupada:
            self.ocupada = False
            self.consumo.clear()  # Limpiar el consumo al liberar la mesa   
        else:
            raise ValueError("La mesa ya está libre.")

    def agregar_pedido(self, producto: Producto, cantidad: float) -> None:
        """Registra un producto y la cantidad consumida en la comanda de la mesa."""
        if cantidad <= 0:
            raise ValueError("La cantidad debe ser mayor que cero.")
        subtotal = producto.precio * cantidad
        item_pedido = {
            "id_producto": producto.id_producto,
            "nombre": producto.nombre,
            "cantidad": cantidad,
            "subtotal": subtotal,
        }
        self.consumo.append(item_pedido)

    """Vamos a calcular el total del pedido de la mesa"""    
    def calcular_total(self) -> float:
        return sum(item.get("subtotal", 0.0) for item in self.consumo)

    """Aquí hacemos la impresión final de la mesa, mostrando su estado y el total del consumo"""
    def __repr__(self) -> str:
        estado = "Ocupada" if self.ocupada else "Libre"
        total = self.calcular_total()
        return f"<Mesa #{self.id_mesa} ({self.capacidad} personas) - Estado: {estado} - Total: ${total:.2f}>"

    """El programa finaliza aquí"""

"""CREADO POR: BURZUM // Correo: lizcanogonzalo2010@gmail.com"""
