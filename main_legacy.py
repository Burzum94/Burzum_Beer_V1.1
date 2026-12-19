import sys
from gestores import GestorMesas, GestorInventario
from entidades import Producto, Mesa

def mostrar_menu_principal() -> None:
    print("\n" + "="*55)
    print("SISTEMA DE GESTIÓN BURZUM BEER - BIENVENIDO A BOOOORDO")
    print("=" * 55)
    print("1. Ver estado de la actual de la sala")
    print("2. Ocupar una mesa")
    print("3. Agregar pedido a una mesa")
    print("4. Cerrar cuenta y liberar mesa")
    print("5. Ver inventario de bodega")
    print("6. Reponer stock de producto")
    print("7. Salir del sistema")
    print("=" * 55)

def ejecutar_sistema() -> None:
    #1. Inicializar los gestores y carga de datos. 
    inventario = GestorInventario()
    sala = GestorMesas()

    inventario.cargar_datos_iniciales()
    sala.cargar_datos_iniciales()

    print("\n Sistema iniciado y datos cargados correctamente.")

    # 2. Bucle principal del sistema
    while True:
        mostrar_menu_principal()
        opcion = input("Seleccione una opción (1-7): ")

        try:
            if opcion == "1":
                # Ver estado actual de la sala
                print("\nEstado actual de la sala:")
                mesas_libres = sala.obtener_mesas_libres()
                mesas_ocupadas = sala.obtener_mesas_ocupadas()
                print(f"\nMesas libres: {len(mesas_libres)}")
                for mesa in mesas_libres:
                    print(f" - {mesa}")
                print(f"\nMesas ocupadas: {len(mesas_ocupadas)}")
                for mesa in mesas_ocupadas:
                    print(f" - {mesa}")

            elif opcion == "2":
                # Ocupar una mesa
                print("\nOcupar una mesa:")
                id_mesa = int(input("Ingrese el ID o numero de la mesa a ocupar: "))
                sala.ocupar_mesa(id_mesa)
                print(f"Mesa {id_mesa} ahora está ocupada.")

            elif opcion == "3":
                # Agregar pedido a una mesa
                print("\nAgregar pedido a una mesa:")
                id_mesa = int(input("Ingrese el ID de la mesa: "))
                # Validación de la interfaz
                mesa = sala.buscar_mesa(id_mesa)
                if not mesa.ocupada:
                    print(f"La mesa #{id_mesa} está libre, primero debes ocuparla (opción 2)")
                    continue #Aquí regresa al menú principal

                #Si la mesa está ocupada entonces procedemos a ejecutar el pedido
                print(f"\n Catalogo de productos disponibles:")

                for prod in inventario.listar_productos():
                    print(f" [{prod.id_producto}] {prod.nombre} - Precio: ${prod.precio:.2f} - Stock: {prod.stock}")
                
                id_producto = int(input("Ingrese el ID del producto a pedir: "))
                cantidad = float(input("Ingrese la cantidad a pedir (ml o unidades): "))

                producto = inventario.buscar_producto (id_producto)
                sala.agregar_pedido_a_mesa(id_mesa, producto, cantidad)
                print(f"Pedido agregado a la mesa {id_mesa}: {cantidad} de {producto.nombre}. Stock restante: {producto.stock}")

            elif opcion == "4":
                # Cerrar cuenta y liberar mesa
                print("\nCerrar cuenta y liberar mesa:")
                id_mesa = int(input("Ingrese el ID de la mesa a liberar: "))
                mesa = sala.buscar_mesa(id_mesa)

                if not mesa.ocupada:
                    print(f"La mesa {id_mesa} ya está libre.")
                    continue

                print(f"\n Comanda de la Mesa {id_mesa}:")
                for item in mesa.consumo:
                    print(f" - {item['nombre']} x{item['cantidad']} = Subtotal: ${item['subtotal']:.2f}")

                total = sala.liberar_mesa(id_mesa)
                print(f"\nTotal a pagar por la Mesa {id_mesa}: ${total:.2f}")
                print(f"Mesa #{id_mesa} ahora está libre.") 

            elif opcion == "5":
                # Ver inventario de bodega
                print("\nInventario de bodega:")
                for prod in inventario.listar_productos():
                    print(f" - {prod}")

            elif opcion == "6":
                # Reponer stock de producto
                print("\nReponer stock de producto:")
                id_producto = int(input("Ingrese el ID del producto a reponer: "))
                cantidad = float(input("Ingrese la cantidad a reponer (ml o unidades): "))
                inventario.reponer_stock(id_producto, cantidad)
                prod = inventario.buscar_producto(id_producto)
                print(f"Stock de {prod.nombre} actualizado. Nuevo stock: {prod.stock}")

            elif opcion == "7":
                # Salir del sistema
                print("\nSaliendo del sistema de BURZUM BEER. {¡¡Nos vemos en la victoria!! AD ASTRA")
                sys.exit()

            else:
                print("La opción que escogiste no está en el menú, vuelve a intentarlo del 1 al 7")
        
        except ValueError as e:
            print(f"\n Error: {e}")
        except Exception as e: 
            print(f"\n Ocurrio un error no previsto: {e}")

if __name__ == "__main__":
    ejecutar_sistema()

"""CREADO POR: BURZUM // Correo: lizcanogonzalo2010@gmail.com"""

    