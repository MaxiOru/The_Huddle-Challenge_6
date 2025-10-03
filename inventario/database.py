"""
Base de datos del microservicio de Inventario
Maneja stock de productos y operaciones básicas de lectura/escritura.
"""

import sqlite3

# Modelo de datos para inventario (representa un producto con su stock)
class Inventario:
    def __init__(self, producto_id, stock_disponible):
        self.producto_id = producto_id
        self.stock_disponible = stock_disponible
    
    # Convertir el objeto a diccionario para devolverlo en respuestas JSON
    def to_dict(self):
        return {
            'producto_id': self.producto_id,
            'stock_disponible': self.stock_disponible
        }

# Clase para manejo de la base de datos SQLite
class InventarioDB:
    def __init__(self, db_path='inventario.db'):
        self.db_path = db_path
        self.init_db()  # Asegura que la tabla exista al instanciar
    
    # Crear tabla si no existe e insertar datos de prueba
    def init_db(self):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS inventario (
                producto_id INTEGER PRIMARY KEY,  -- ID único del producto
                stock_disponible INTEGER NOT NULL DEFAULT 0  -- Stock inicial
            )
        ''')
        
        # Insertar datos iniciales solo si la tabla está vacía
        cursor.execute('SELECT COUNT(*) FROM inventario')
        if cursor.fetchone()[0] == 0:
            inventario_prueba = [
                (1, 100),  # Remeras
                (2, 50),   # Tazas
                (3, 25)    # Stickers
            ]
            cursor.executemany(
                'INSERT INTO inventario (producto_id, stock_disponible) VALUES (?, ?)',
                inventario_prueba
            )
        
        conn.commit()
        conn.close()
    
    # Obtener todos los productos como lista de objetos Inventario
    def obtener_todos_productos(self):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('SELECT producto_id, stock_disponible FROM inventario')
        rows = cursor.fetchall()
        conn.close()
        productos = []
        for row in rows:
            # Cada fila se transforma en un objeto Inventario
            productos.append(Inventario(row[0], row[1]))
        return productos

    # Crear o actualizar el stock de un producto (upsert)
    def guardar_stock(self, producto_id: int, stock_disponible: int) -> bool:
        """
        Guarda el stock para un producto. 
        Si existe, actualiza; si no existe, lo crea.
        Retorna True si se creó, False si se actualizó.
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Intentar actualizar primero el stock de un producto ya existente
        cursor.execute(
            'UPDATE inventario SET stock_disponible = ? WHERE producto_id = ?',
            (stock_disponible, producto_id)
        )
        
        created = False
        if cursor.rowcount == 0:
            # Si no existía, se inserta un nuevo registro
            cursor.execute(
                'INSERT INTO inventario (producto_id, stock_disponible) VALUES (?, ?)',
                (producto_id, stock_disponible)
            )
            created = True
        
        conn.commit()
        conn.close()
        return created
