"""
Microservicio de Productos
Gestiona el catálogo de productos (crear, listar, consultar, eliminar)
"""

from flask import Flask, request, jsonify
import os
from dotenv import load_dotenv
from functools import wraps
from database import ProductosDB

# Cargar configuración
load_dotenv()

app = Flask(__name__)
app.config['DEBUG'] = os.getenv('DEBUG', 'false').lower() == 'true'




# Configuración del servicio
SERVICE_NAME = os.getenv('SERVICE_NAME')
AUTH_TOKEN = os.getenv('AUTH_TOKEN')
DB_PATH = os.getenv('DB_PATH')
PORT = int(os.getenv('SERVICE_PORT'))

# Inicializar base de datos
db = ProductosDB(DB_PATH)

# Decorador para verificar autenticación
def verificar_token(funcion):
    @wraps(funcion)
    def decorator(*args, **kwargs):
        token = request.headers.get('Authorization')
        
        if not token:
            return jsonify({
                'error': 'Token de autenticación requerido',
            }), 401
        
        if token.replace('Bearer ', '') != AUTH_TOKEN:
            return jsonify({
                'error': 'Token inválido',
            }), 401
        
        return funcion(*args, **kwargs)
    return decorator

# Endpoint para listar todos los productos
@app.route('/productos', methods=['GET'])
def listar_productos():
    try:
        productos = db.obtener_todos()
        return jsonify([p.to_dict() for p in productos])
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# Endpoint para obtener un producto específico
@app.route('/productos/<int:id>', methods=['GET'])
def obtener_producto(id):
    try:
        producto = db.obtener_por_id(id)
        if producto:
            return jsonify(producto.to_dict())
        return jsonify({'error': 'Producto no encontrado'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# Endpoint para crear un nuevo producto (requiere autenticación)
@app.route('/productos', methods=['POST'])
@verificar_token
def crear_producto():
    try:
        data = request.get_json()
        if not data or not data.get('nombre') or not data.get('precio'):
            return jsonify({'error': 'Nombre y precio son requeridos'}), 400
        
        id = db.crear(
            data['nombre'],
            data.get('descripcion', ''),
            data['precio']
        )
        return jsonify({'id': id, 'mensaje': 'Producto creado'}), 201
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# Endpoint para eliminar un producto (requiere autenticación)
@app.route('/productos/<int:id>', methods=['DELETE'])
@verificar_token
def eliminar_producto(id):
    try:
        eliminado = db.eliminar(id)
        if eliminado:
            return jsonify({'mensaje': 'Producto eliminado'})
        return jsonify({'error': 'Producto no encontrado'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500


if __name__ == '__main__':
    print(f"Microservicio de {SERVICE_NAME.title()}")
    print(f"Puerto: {PORT}")
    print(f"Debug mode: {app.config['DEBUG']}")
    app.run(debug=app.config['DEBUG'], port=PORT)