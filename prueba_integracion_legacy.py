from gestores import GestorMesas, GestorInventario

def ejecutar_prueba_integracion():
    # 1. Inicializar los gestores
    inventario = GestorInventario()
    sala = GestorMesas()

    # 2. Cargamos los datos iniciales de productos y mesas
    inventario.cargar_datos_iniciales()
    sala.cargar_datos_iniciales()

    print("Datos iniciales cargados con exito.")
    print(f" - Productos en bodega: {len(inventario.listar_productos())}")
    print(f" - Mesas disponibles: {len(sala.listar_mesas())}\n")

    # 3. Consultar mesas libres
    mesas_libres = sala.obtener_mesas_libres()
    print(f" - Mesas libres: {len(mesas_libres)}\n")

    # 4. Ocupar una mesa #1
    print("\n Llegada de clientes a la Mesa #1")
    sala.ocupar_mesa(1)
    mesa1 = sala.buscar_mesa(1)
    print(f"Estado Mesa #1: {mesa1}\n")

    # 5. Agregar pedidos a la mesa #1
    producto_spitfire = inventario.buscar_producto(1)  # Producto con ID 1
    producto_alitas = inventario.buscar_producto(4)    # Producto con ID 2  

    print(f"\n Stock inicial de {producto_spitfire.nombre}: {producto_spitfire.stock} ml")

    # Cliente pide 1000ml de cerveza Spitfire (2 pintas de 500ml)
    sala.agregar_pedido_a_mesa(id_mesa=1, producto = producto_spitfire, cantidad = 1000)
    # Cliente pide 1 porción de alitas
    sala.agregar_pedido_a_mesa(id_mesa=1, producto = producto_alitas, cantidad = 1)
    print(f"Stock de {producto_spitfire.nombre} después del pedido: {producto_spitfire.stock} ml")
    print(f"Estado actualizado Mesa #1: {mesa1}\n")
    print(f"Stock de {producto_alitas.nombre} después del pedido: {producto_alitas.stock} unidades")

    # 6. Prueba de protección contra errores (Fuerza Bruta)

    print(f"\n Probando protección contra errores (Fuerza Bruta)")

    # Intentar pedir el pedido a una mesa libre (Mesa #2) ---> Debe fallar
    try:
        sala.agregar_pedido_a_mesa(id_mesa=2, producto = producto_spitfire, cantidad = 500)
    except ValueError as e:
        print(f"Error esperado al intentar pedir en una mesa libre: {e}")

    # Intentar pedir más cantidad de producto que el stock disponible ---> Debe fallar
    try:
        sala.agregar_pedido_a_mesa(id_mesa=1, producto = producto_spitfire, cantidad = 1000000)
    except ValueError as e:
        print(f"Error esperado al intentar pedir más cantidad de producto que el stock disponible: {e}")

    # 7. Cierre de cuenta y leberación de la mesa #1
    print(f"\nCierre de cuenta y liberación de la Mesa #1")
    total_recibido = sala.liberar_mesa(1)
    print(f"Total a pagar por la Mesa #1: ${total_recibido:.2f}")
    print(f"Estado final Mesa #1: {mesa1}\n")

    print("\n Prueba de integración finalizada con éxito.")

if __name__ == "__main__":
    ejecutar_prueba_integracion()

"""Fin del programa para las pruebas de a integración de gestores y clases"""

"""CREADO POR: BURZUM // Correo: lizcanogonzalo2010@gmail.com"""