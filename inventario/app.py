"""
Microservicio de Inventario
Gestiona el stock disponible de productos.
"""

from flask import Flask, jsonify, request
import os
from dotenv import load_dotenv
from functools import wraps
from database import InventarioDB

# Cargar configuración desde el archivo .env
load_dotenv()

app = Flask(__name__)

# Configuración general del microservicio
SERVICE_NAME = os.getenv('SERVICE_NAME')
AUTH_TOKEN = os.getenv('AUTH_TOKEN')
DB_PATH = os.getenv('DB_PATH')
PORT = int(os.getenv('SERVICE_PORT'))
DEBUG = os.getenv('DEBUG').lower() == 'true'

# Inicializar base de datos de inventario
db = InventarioDB(DB_PATH)

# Decorador para verificar token Bearer en endpoints sensibles
def verificar_token(f):
    @wraps(f)
    def decorador(*args, **kwargs):
        token = request.headers.get('Authorization', '').replace('Bearer ', '')
        if token != AUTH_TOKEN:
            return jsonify({'error': 'Token inválido'}), 401  # 401 = no autorizado
        return f(*args, **kwargs)
    return decorador

# GET: obtener todo el inventario en formato JSON
@app.route('/inventario', methods=['GET'])
def obtener_inventario_completo():
    try:
        productos = db.obtener_todos_productos()
        if productos:
            return jsonify([producto.to_dict() for producto in productos])  # 200 = OK
        return jsonify({'mensaje': 'No hay productos en inventario', 'productos': []})  # 200 = OK sin datos
    except Exception as e:
        return jsonify({'error': str(e)}), 500  # 500 = error interno del servidor

# POST: crear o actualizar stock de un producto
@app.route('/inventario', methods=['POST'])
@verificar_token
def guardar_stock():
    try:
        data = request.get_json()
        producto_id = data.get('producto_id')
        stock_disponible = data.get('stock_disponible')

        # Validaciones básicas
        if producto_id is None or stock_disponible is None:
            return jsonify({'error': 'producto_id y stock_disponible son requeridos'}), 400  # 400 = datos inválidos
        try:
            producto_id = int(producto_id)
            stock_disponible = int(stock_disponible)
        except ValueError:
            return jsonify({'error': 'producto_id y stock_disponible deben ser enteros'}), 400  # 400 = tipo incorrecto
        if stock_disponible < 0:
            return jsonify({'error': 'stock_disponible no puede ser negativo'}), 400  # 400 = validación fallida

        # Guardar o actualizar producto
        creado = db.guardar_stock(producto_id, stock_disponible)
        mensaje = 'Creado' if creado else 'Actualizado'
        return jsonify({
            'mensaje': mensaje,
            'producto_id': producto_id,
            'stock_disponible': stock_disponible
        }), 201 if creado else 200  # 201 = creado, 200 = actualizado
    except Exception as e:
        return jsonify({'error': str(e)}), 500  # 500 = error interno

# Punto de entrada del microservicio
if __name__ == '__main__':
    print(f"Microservicio de {SERVICE_NAME.title()}")
    print(f"Puerto: {PORT}")
    print(f"Debug mode: {DEBUG}")
    app.run(debug=DEBUG, port=PORT)
