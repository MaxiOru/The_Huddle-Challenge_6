"""
Microservicio de Inventario
Gestiona el stock disponible de productos
"""

from flask import Flask, jsonify, request
import os
from dotenv import load_dotenv
from functools import wraps
from database import InventarioDB

# Cargar configuración
load_dotenv()

app = Flask(__name__)
app.config['DEBUG'] = os.getenv('DEBUG', 'false').lower() == 'true'




# Configuración del microservicio
SERVICE_NAME = os.getenv('SERVICE_NAME')
AUTH_TOKEN = os.getenv('AUTH_TOKEN')
DB_PATH = os.getenv('DB_PATH')
PORT = int(os.getenv('SERVICE_PORT'))

# Inicializar base de datos
db = InventarioDB(DB_PATH)

# Verificación simple por token Bearer para proteger operaciones de escritura
def verificar_token(f):
    @wraps(f)
    def decorador(*args, **kwargs):
        token = request.headers.get('Authorization', '').replace('Bearer ', '')
        if token != AUTH_TOKEN:
            return jsonify({'error': 'Token inválido'}), 401
        return f(*args, **kwargs)
    return decorador

# Endpoint para obtener todos los productos del inventario
@app.route('/inventario', methods=['GET'])
def obtener_inventario_completo():
    try:
        productos = db.obtener_todos_productos()
        if productos:
            return jsonify([producto.to_dict() for producto in productos])
        return jsonify({'mensaje': 'No hay productos en inventario', 'productos': []})
    except Exception as e:
        return jsonify({'error': str(e)}), 500



# Endpoint para crear/actualizar stock de un producto
@app.route('/inventario', methods=['POST'])
@verificar_token
def guardar_stock():
    try:
        data = request.get_json() or {}
        producto_id = data.get('producto_id')
        stock_disponible = data.get('stock_disponible')

        # Validaciones básicas
        if producto_id is None or stock_disponible is None:
            return jsonify({'error': 'producto_id y stock_disponible son requeridos'}), 400
        try:
            producto_id = int(producto_id)
            stock_disponible = int(stock_disponible)
        except ValueError:
            return jsonify({'error': 'producto_id y stock_disponible deben ser enteros'}), 400
        if stock_disponible < 0:
            return jsonify({'error': 'stock_disponible no puede ser negativo'}), 400

        creado = db.guardar_stock(producto_id, stock_disponible)
        mensaje = 'Creado' if creado else 'Actualizado'
        return jsonify({'mensaje': mensaje, 'producto_id': producto_id, 'stock_disponible': stock_disponible}), 201 if creado else 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500


if __name__ == '__main__':
    print(f"Microservicio de {SERVICE_NAME.title()}")
    print(f"Puerto: {PORT}")
    print(f"Debug mode: {app.config['DEBUG']}")
    app.run(debug=app.config['DEBUG'], port=PORT)