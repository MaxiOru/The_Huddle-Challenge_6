"""
Base de datos del microservicio de Pedidos
Maneja la gestión de pedidos de clientes
"""

import sqlite3
from datetime import datetime

# Modelo de datos para pedidos
class Pedido:
    def __init__(self, id, producto_id, cantidad, cliente, estado='pendiente', fecha_creacion=None):
        self.id = id
        self.producto_id = producto_id
        self.cantidad = cantidad
        self.cliente = cliente
        self.estado = estado
        # Si no se recibe fecha de creación, se genera con la hora actual en formato ISO
        self.fecha_creacion = fecha_creacion or datetime.now().isoformat()
    
    # Convertir a diccionario para JSON (útil al devolver respuestas en APIs)
    def to_dict(self):
        return {
            'id': self.id,
            'producto_id': self.producto_id,
            'cantidad': self.cantidad,
            'cliente': self.cliente,
            'estado': self.estado,
            'fecha_creacion': self.fecha_creacion
        }

# Clase para manejo de base de datos (CRUD sobre pedidos)
class PedidosDB:
    def __init__(self, db_path='pedidos.db'):
        self.db_path = db_path
        self.init_db()  # Se asegura de que la tabla exista al inicializar
    
    # Inicializar base de datos con tabla de pedidos
    def init_db(self):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS pedidos (
                id INTEGER PRIMARY KEY AUTOINCREMENT, -- identificador único autoincremental
                producto_id INTEGER NOT NULL,         -- referencia al producto comprado
                cantidad INTEGER NOT NULL,            -- cantidad pedida por el cliente
                cliente TEXT NOT NULL,                -- nombre o identificador del cliente
                estado TEXT NOT NULL DEFAULT 'pendiente', -- estado del pedido (ej: pendiente, cancelado)
                fecha_creacion TEXT NOT NULL          -- fecha de creación en formato texto (ISO)
            )
        ''')
        conn.commit()
        conn.close()
    
    # Obtener todos los pedidos ordenados por ID descendente (los más recientes primero)
    def obtener_todos(self):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('SELECT id, producto_id, cantidad, cliente, estado, fecha_creacion FROM pedidos ORDER BY id DESC')
        pedidos = []
        for row in cursor.fetchall():
            # Convertir cada fila en un objeto Pedido para trabajar de forma más estructurada
            pedidos.append(Pedido(row[0], row[1], row[2], row[3], row[4], row[5]))
        conn.close()
        return pedidos
    
    # Obtener un pedido específico por su ID
    def obtener_por_id(self, id):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('SELECT id, producto_id, cantidad, cliente, estado, fecha_creacion FROM pedidos WHERE id = ?', (id,))
        row = cursor.fetchone()
        conn.close()
        if row:
            return Pedido(row[0], row[1], row[2], row[3], row[4], row[5])
        return None  # Si no existe, devuelve None
    
    # Crear un nuevo pedido y devolver el ID generado
    def crear(self, producto_id, cantidad, cliente):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        fecha_creacion = datetime.now().isoformat()  # Guardamos fecha de creación en el momento exacto
        cursor.execute(
            'INSERT INTO pedidos (producto_id, cantidad, cliente, estado, fecha_creacion) VALUES (?, ?, ?, ?, ?)',
            (producto_id, cantidad, cliente, 'pendiente', fecha_creacion)
        )
        id = cursor.lastrowid  # Recupera el ID autogenerado del pedido
        conn.commit()
        conn.close()
        return id
    
    # Actualizar el estado de un pedido (ejemplo: de pendiente a cancelado o completado)
    def actualizar_estado(self, id, nuevo_estado):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute(
            'UPDATE pedidos SET estado = ? WHERE id = ?',
            (nuevo_estado, id)
        )
        affected = cursor.rowcount  # rowcount indica cuántas filas fueron modificadas
        conn.commit()
        conn.close()
        return affected > 0  # Devuelve True si realmente se actualizó algún pedido
