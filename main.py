"""Punto de entrada CLI del sistema Burzum Beer.

Este CLI usa la capa de compatibilidad ``gestores.py``, que persiste los datos
en la misma base SQLite que la API (``backend/burzum_beer.db``).
"""

from __future__ import annotations

import sys

from entidades import Mesa, Producto  # noqa: F401 (re-export/compatibilidad)
from gestores import GestorInventario, GestorMesas


def mostrar_menu_principal() -> None:
    print("\n" + "=" * 55)
    print("SISTEMA DE GESTIÓN BURZUM BEER - BIENVENIDO A BORDO")
    print("=" * 55)
    print("1. Ver estado actual de la sala")
    print("2. Ocupar una mesa")
    print("3. Agregar pedido a una mesa")
    print("4. Cerrar cuenta y liberar mesa")
    print("5. Ver inventario de bodega")
    print("6. Reponer stock de producto")
    print("7. Salir del sistema")
    print("=" * 55)


def ejecutar_sistema() -> None:
    # 1. Inicializar gestores (crean BD/semilla automáticamente si hace falta).
    inventario = GestorInventario()
    sala = GestorMesas()
    inventario.cargar_datos_iniciales()
    sala.cargar_datos_iniciales()

    print("\nSistema iniciado y datos cargados correctamente.")

    # 2. Bucle principal del sistema.
    while True:
        mostrar_menu_principal()
        opcion = input("Seleccione una opción (1-7): ").strip()

        try:
            if opcion == "1":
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
                print("\nOcupar una mesa:")
                id_mesa = int(input("Ingrese el ID o número de la mesa a ocupar: "))
                sala.ocupar_mesa(id_mesa)
                print(f"Mesa {id_mesa} ahora está ocupada.")

            elif opcion == "3":
                print("\nAgregar pedido a una mesa:")
                id_mesa = int(input("Ingrese el ID de la mesa: "))
                mesa = sala.buscar_mesa(id_mesa)
                if not mesa.ocupada:
                    print(f"La mesa #{id_mesa} está libre. Primero debes ocuparla (opción 2).")
                    continue

                print("\nCatálogo de productos disponibles:")
                for prod in inventario.listar_productos():
                    print(
                        f" [{prod.id_producto}] {prod.nombre} - "
                        f"Precio: ${prod.precio:.2f} - Stock: {prod.stock}"
                    )

                id_producto = int(input("Ingrese el ID del producto a pedir: "))
                cantidad = float(input("Ingrese la cantidad a pedir (ml o unidades): "))

                producto = inventario.buscar_producto(id_producto)
                sala.agregar_pedido_a_mesa(id_mesa, producto, cantidad)
                # Consultar stock actualizado real desde BD.
                producto_actualizado = inventario.buscar_producto(id_producto)
                print(
                    f"Pedido agregado a la mesa {id_mesa}: {cantidad} de {producto.nombre}. "
                    f"Stock restante: {producto_actualizado.stock}"
                )

            elif opcion == "4":
                print("\nCerrar cuenta y liberar mesa:")
                id_mesa = int(input("Ingrese el ID de la mesa a liberar: "))
                mesa = sala.buscar_mesa(id_mesa)

                if not mesa.ocupada:
                    print(f"La mesa {id_mesa} ya está libre.")
                    continue

                print(f"\nComanda de la Mesa {id_mesa}:")
                for item in mesa.consumo:
                    print(
                        f" - {item['nombre']} x{item['cantidad']} = "
                        f"Subtotal: ${item['subtotal']:.2f}"
                    )

                total = sala.liberar_mesa(id_mesa)
                print(f"\nTotal a pagar por la Mesa {id_mesa}: ${total:.2f}")
                print(f"Mesa #{id_mesa} ahora está libre.")

            elif opcion == "5":
                print("\nInventario de bodega:")
                for prod in inventario.listar_productos():
                    print(f" - {prod}")

            elif opcion == "6":
                print("\nReponer stock de producto:")
                id_producto = int(input("Ingrese el ID del producto a reponer: "))
                cantidad = float(input("Ingrese la cantidad a reponer (ml o unidades): "))
                inventario.reponer_stock(id_producto, cantidad)
                prod = inventario.buscar_producto(id_producto)
                print(f"Stock de {prod.nombre} actualizado. Nuevo stock: {prod.stock}")

            elif opcion == "7":
                print("\nSaliendo del sistema de BURZUM BEER. ¡¡Nos vemos en la victoria!! AD ASTRA")
                sys.exit(0)

            else:
                print("La opción que escogiste no está en el menú. Vuelve a intentarlo (1 al 7).")

        except ValueError as e:
            print(f"\nError: {e}")
        except KeyboardInterrupt:
            print("\n\nSalida forzada por el usuario. ¡Hasta pronto!")
            sys.exit(0)
        except Exception as e:
            print(f"\nOcurrió un error no previsto: {e}")


if __name__ == "__main__":
    ejecutar_sistema()

"""CREADO POR: BURZUM // Correo: lizcanogonzalo2010@gmail.com"""
