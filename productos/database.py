"""
Base de datos del microservicio de Productos
Maneja el catálogo de productos
"""

import sqlite3

# Modelo de datos para productos
class Producto:
    def __init__(self, id, nombre, descripcion, precio):
        self.id = id
        self.nombre = nombre
        self.descripcion = descripcion
        self.precio = precio
    
    # Convertir a diccionario para JSON (muy útil al devolver respuestas en APIs REST)
    def to_dict(self):
        return {
            'id': self.id,
            'nombre': self.nombre,
            'descripcion': self.descripcion,
            'precio': self.precio
        }

# Clase para manejo de base de datos (CRUD sobre productos)
class ProductosDB:
    def __init__(self, db_path='productos.db'):
        self.db_path = db_path
        self.init_db()  # Se asegura que la tabla exista al crear la clase
    
    # Inicializar base de datos con datos de prueba
    def init_db(self):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS productos (
                id INTEGER PRIMARY KEY AUTOINCREMENT, -- identificador único y autoincremental
                nombre TEXT NOT NULL,                 -- nombre del producto
                descripcion TEXT,                     -- descripción corta
                precio REAL NOT NULL                  -- precio en formato decimal (REAL en SQLite)
            )
        ''')
        
        # Insertar datos de prueba si la tabla está vacía (sirve como "seed" inicial)
        cursor.execute('SELECT COUNT(*) FROM productos')
        if cursor.fetchone()[0] == 0:
            productos_prueba = [
                ('Remera', 'Remeras personalizadas segun tus pengupoints', 60.000),
                ('Taza', 'tazas en varios diseños de penguin', 25.000),
                ('Stiker', 'stikers aderibles a tu taza o hoppie para mostrar que sos un pinguino', 7.000)
            ]
            # executemany inserta múltiples registros en una sola llamada, más eficiente que hacer un insert por producto
            cursor.executemany(
                'INSERT INTO productos (nombre, descripcion, precio) VALUES (?, ?, ?)',
                productos_prueba
            )
        
        conn.commit()  # Confirmar cambios en la base
        conn.close()   # Liberar recursos
    
    # Obtener todos los productos del catálogo
    def obtener_todos(self):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('SELECT id, nombre, descripcion, precio FROM productos')
        productos = []
        for row in cursor.fetchall():
            # Convertimos cada fila en un objeto Producto para trabajar en código orientado a objetos
            productos.append(Producto(row[0], row[1], row[2], row[3]))
        conn.close()
        return productos
    
    # Obtener un producto específico por ID
    def obtener_por_id(self, id):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('SELECT id, nombre, descripcion, precio FROM productos WHERE id = ?', (id,))
        row = cursor.fetchone()
        conn.close()
        if row:
            return Producto(row[0], row[1], row[2], row[3])
        return None  # Si no encuentra nada, retorna None
    
    # Crear un nuevo producto y devolver el ID generado
    def crear(self, nombre, descripcion, precio):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute(
            'INSERT INTO productos (nombre, descripcion, precio) VALUES (?, ?, ?)',
            (nombre, descripcion, precio)
        )
        id = cursor.lastrowid  # lastrowid devuelve el ID autogenerado
        conn.commit()
        conn.close()
        return id
    
    # Eliminar un producto por ID
    def eliminar(self, id):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('DELETE FROM productos WHERE id = ?', (id,))
        affected = cursor.rowcount  # rowcount indica cuántos registros se eliminaron realmente
        conn.commit()
        conn.close()
        return affected > 0  # Devuelve True si eliminó al menos un registro
