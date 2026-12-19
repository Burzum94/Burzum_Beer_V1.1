"""Prueba de integración manual (script) del prototipo alineado.

Usa la capa de compatibilidad ``gestores.py``, que persiste en la misma BD
SQLite que la API. Ejecutar desde la raíz del proyecto:
    python prueba_integracion.py
"""

from gestores import GestorInventario, GestorMesas


def ejecutar_prueba_integracion() -> None:
    inventario = GestorInventario()
    sala = GestorMesas()

    inventario.cargar_datos_iniciales()
    sala.cargar_datos_iniciales()

    print("Datos iniciales cargados con éxito.")
    print(f" - Productos en bodega: {len(inventario.listar_productos())}")
    print(f" - Mesas disponibles: {len(sala.listar_mesas())}\n")

    mesas_libres = sala.obtener_mesas_libres()
    print(f" - Mesas libres: {len(mesas_libres)}\n")

    print("\nLlegada de clientes a la Mesa #1")
    sala.ocupar_mesa(1)
    mesa1 = sala.buscar_mesa(1)
    print(f"Estado Mesa #1: {mesa1}\n")

    producto_spitfire = inventario.buscar_producto(1)
    producto_alitas = inventario.buscar_producto(4)

    print(f"\nStock inicial de {producto_spitfire.nombre}: {producto_spitfire.stock} ml")

    sala.agregar_pedido_a_mesa(id_mesa=1, producto=producto_spitfire, cantidad=1000)
    sala.agregar_pedido_a_mesa(id_mesa=1, producto=producto_alitas, cantidad=1)

    # Consultar estado actualizado desde BD.
    producto_spitfire = inventario.buscar_producto(1)
    producto_alitas = inventario.buscar_producto(4)
    mesa1 = sala.buscar_mesa(1)
    print(f"Stock de {producto_spitfire.nombre} después del pedido: {producto_spitfire.stock} ml")
    print(f"Estado actualizado Mesa #1: {mesa1}\n")
    print(f"Stock de {producto_alitas.nombre} después del pedido: {producto_alitas.stock} unidades")

    print("\nProbando protección contra errores (Fuerza Bruta)")
    try:
        sala.agregar_pedido_a_mesa(id_mesa=2, producto=producto_spitfire, cantidad=500)
    except ValueError as e:
        print(f"Error esperado al intentar pedir en una mesa libre: {e}")

    try:
        sala.agregar_pedido_a_mesa(id_mesa=1, producto=producto_spitfire, cantidad=1000000)
    except ValueError as e:
        print(f"Error esperado por stock insuficiente: {e}")

    print("\nCierre de cuenta y liberación de la Mesa #1")
    total_recibido = sala.liberar_mesa(1)
    print(f"Total a pagar por la Mesa #1: ${total_recibido:.2f}")
    print(f"Estado final Mesa #1: {sala.buscar_mesa(1)}\n")

    print("\nPrueba de integración finalizada con éxito.")


if __name__ == "__main__":
    ejecutar_prueba_integracion()
