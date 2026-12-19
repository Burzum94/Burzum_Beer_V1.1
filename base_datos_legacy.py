import sqlite3

DB_NAME = "burzum_beer.db"

def obtener_conexion():
    """Aquí se establece y se retorna la conexión con la base de datos SQLite"""
    conn = sqlite3.connect(DB_NAME)
    # Hablitamos las claves foráneas en SQLite
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

def inicializar_base_datos():
    """Creanis las tablas necesarias por si aún no existen"""
    with obtener_conexion() as conn:
        cursor = conn.cursor()

        # 1. Tabla de Productos
        cursor.execute( 
            """ 
            CREATE TABLE IF NOT EXISTS productos ( 
                id_producto INTEGER PRIMARY KEY, 
                nombre TEXT NOT NULL, 
                precio REAL NOT NULL, 
                categoria TEXT NOT NULL, 
                stock REAL NOT NULL 
            ); 
        """ 
        )

        # 2. Tabla de Mesas
        cursor.execute( 
            """ 
            CREATE TABLE IF NOT EXISTS mesas ( 
                id_mesa INTEGER PRIMARY KEY, 
                capacidad INTEGER NOT NULL, 
                ocupada INTEGER NOT NULL DEFAULT 0, 
            ); 
        """ 
        )

        # 3. Tabla de pedidos 
        cursor.execute( 
            """ 
            CREATE TABLE IF NOT EXISTS pedidos_mesa ( 
                id_pedido INTEGER PRIMARY KEY AUTOINCREMENT, 
                id_mesa INTEGER NOT NULL, 
                id_producto INTEGER NOT NULL, 
                nombre_producto TEXT NOT NULL, 
                cantidad REAL NOT NULL,
                subtotal REAL NOT NULL,
                FOREIGN KEY (id_mesa) REFERENCES mesas(id_mesa),
                FOREING KEY (id_producto) REFERENCES productos(id_producto)
            ); 
        """ 
        )

        conn.commit()
    print("Base de datos 'burzum_beer.db' inicializada correctamente")

if __name__ == "__main__":
    inicializar_base_datos()

"""Aquí finaliza este programa de integracion de base de datos"""

"""CREADO POR: BURZUM // Correo: lizcanogonzalo2010@gmail.com"""