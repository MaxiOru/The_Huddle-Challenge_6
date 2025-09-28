"""
Microservicio de Pedidos con Circuit Breaker
Endpoints: GET /pedidos, POST /pedidos, DELETE /pedidos/<id>
"""

from flask import Flask, request, jsonify
import os
from dotenv import load_dotenv
from functools import wraps
from database import PedidosDB
from http_retry import get_with_retry

load_dotenv()

app = Flask(__name__)
app.config['DEBUG'] = os.getenv('DEBUG', 'false').lower() == 'true'

# Configuración de servicios externos
PRODUCTOS_SERVICE_URL = os.getenv('PRODUCTOS_SERVICE_URL')
INVENTARIO_SERVICE_URL = os.getenv('INVENTARIO_SERVICE_URL')

# Configuración del microservicio
SERVICE_NAME = os.getenv('SERVICE_NAME')
AUTH_TOKEN = os.getenv('AUTH_TOKEN')
DB_PATH = os.getenv('DB_PATH')
PORT = int(os.getenv('SERVICE_PORT'))

# Inicializar base de datos
db = PedidosDB(DB_PATH)

# Decorador para verificar autenticación
def verificar_token(f):
    @wraps(f)
    def decorador(*args, **kwargs):
        token = request.headers.get('Authorization', '').replace('Bearer ', '')
        if token != AUTH_TOKEN:
            return jsonify({'error': 'Token inválido'}), 401
        return f(*args, **kwargs)
    return decorador

# Endpoint para listar todos los pedidos
@app.route('/pedidos', methods=['GET'])
@verificar_token
def listar_pedidos():
    pedidos = [p.to_dict() for p in db.obtener_todos()]
    return {"pedidos": pedidos}


# Endpoint para crear un nuevo pedido
@app.route('/pedidos', methods=['POST'])
@verificar_token
def crear_pedido():
    data = request.get_json()
    producto_id = data.get('producto_id')
    cantidad = data.get('cantidad')
    cliente = data.get('cliente')
    
    if not producto_id or not cantidad or not cliente:
        return {"error": "Faltan datos: producto_id, cantidad, cliente"}, 400
    
    # Verificar que el producto existe (con reintentos)
    response = get_with_retry(f"{PRODUCTOS_SERVICE_URL}/productos/{producto_id}")
    if not response:
        return {"error": "Producto no disponible (reintentos agotados)"}, 400
    if response.status_code != 200:
        return {"error": "Producto no encontrado"}, 404

    # Verificar stock en inventario (si está configurado el servicio)
    if INVENTARIO_SERVICE_URL:
        inv_resp = get_with_retry(f"{INVENTARIO_SERVICE_URL}/inventario")
        if not inv_resp:
            return {"error": "Inventario no disponible (reintentos agotados)"}, 503
        try:
            inv_json = inv_resp.json()
            # El endpoint de inventario devuelve lista o un objeto con 'productos': [] si vacío
            if isinstance(inv_json, dict) and 'productos' in inv_json:
                inventario_lista = inv_json.get('productos', [])
            else:
                inventario_lista = inv_json if isinstance(inv_json, list) else []

            # Buscar el producto y verificar stock
            match = next((item for item in inventario_lista if int(item.get('producto_id', -1)) == int(producto_id)), None)
            if not match or int(match.get('stock_disponible', 0)) < int(cantidad):
                return {"error": "Stock insuficiente o no registrado en inventario"}, 409
        except Exception:
            return {"error": "Respuesta inválida de inventario"}, 502

    # Crear pedido
    try:
        pedido_id = db.crear(producto_id, cantidad, cliente)
        return {"pedido_id": pedido_id, "mensaje": "Pedido creado exitosamente"}, 201
    except Exception as e:
        return {"error": f"No se pudo crear el pedido: {str(e)}"}, 500


# Endpoint para cancelar un pedido
@app.route('/pedidos/<int:pedido_id>', methods=['DELETE'])
@verificar_token
def cancelar_pedido(pedido_id):
    pedido = db.obtener_por_id(pedido_id)
    if pedido:
        eliminado = db.actualizar_estado(pedido_id, 'cancelado')
        if eliminado:
            return {"message": "Cancelado"}
    return {"error": "No encontrado"}, 404

if __name__ == '__main__':
    print(f"Microservicio de {SERVICE_NAME.title()} con Retry")
    print(f"Puerto: {PORT}")
    print(f"Debug mode: {app.config['DEBUG']}")
    app.run(debug=app.config['DEBUG'], port=PORT)