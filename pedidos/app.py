"""
Microservicio de Pedidos con Circuit Breaker
Endpoints: GET /pedidos, POST /pedidos, DELETE /pedidos/<id>
"""

from flask import Flask, request, jsonify
import os
from dotenv import load_dotenv
from functools import wraps
from database import PedidosDB
from http_retry import get_with_retry  # Cliente HTTP con reintentos automáticos

load_dotenv()

app = Flask(__name__)

# Configuración de servicios externos (consultas a otros microservicios)
PRODUCTOS_SERVICE_URL = os.getenv('PRODUCTOS_SERVICE_URL')
INVENTARIO_SERVICE_URL = os.getenv('INVENTARIO_SERVICE_URL')

# Configuración propia del microservicio
SERVICE_NAME = os.getenv('SERVICE_NAME')
AUTH_TOKEN = os.getenv('AUTH_TOKEN')
DB_PATH = os.getenv('DB_PATH')
PORT = int(os.getenv('SERVICE_PORT'))
DEBUG = os.getenv('DEBUG').lower() == 'true'

# Inicializar base de datos de pedidos
db = PedidosDB(DB_PATH)

# Decorador para verificar autenticación con token Bearer
def verificar_token(f):
    @wraps(f)
    def decorador(*args, **kwargs):
        token = request.headers.get('Authorization', '').replace('Bearer ', '')
        if token != AUTH_TOKEN:
            return jsonify({'error': 'Token inválido'}), 401  # 401 = no autorizado
        return f(*args, **kwargs)
    return decorador

# GET: listar todos los pedidos
@app.route('/pedidos', methods=['GET'])
def listar_pedidos():
    pedidos = [p.to_dict() for p in db.obtener_todos()]
    if pedidos:
        return jsonify({"pedidos": pedidos})  # 200 OK
    else:
        return jsonify({"message": "no hay pedidos"})  # 200 OK, pero sin resultados

# POST: crear un nuevo pedido
@app.route('/pedidos', methods=['POST'])
@verificar_token
def crear_pedido():
    data = request.get_json()
    producto_id = data.get('producto_id')
    cantidad = data.get('cantidad')
    cliente = data.get('cliente')
    
    # Validación de datos requeridos
    if not producto_id or not cantidad or not cliente:
        return jsonify({"error": "Faltan datos: producto_id, cantidad, cliente"}), 400  # 400 = solicitud incorrecta
    
    # Verificar que el producto existe usando reintentos automáticos
    response = get_with_retry(f"{PRODUCTOS_SERVICE_URL}/productos/{producto_id}")
    if not response:
        return jsonify({"error": "Producto no disponible (reintentos agotados)"}), 400
    if response.status_code != 200:
        return jsonify({"error": "Producto no encontrado"}), 404  # 404 = recurso inexistente

    # Consultar stock en el servicio de inventario
    inv_resp = get_with_retry(f"{INVENTARIO_SERVICE_URL}/inventario")
    if not inv_resp:
        return jsonify({"error": "Inventario no disponible (reintentos agotados)"}), 503  # 503 = servicio no disponible
    try:
        inv_json = inv_resp.json()
        # El inventario puede responder como lista o dict con 'productos'
        if isinstance(inv_json, dict) and 'productos' in inv_json:
            inventario_lista = inv_json.get('productos', [])
        else:
            inventario_lista = inv_json if isinstance(inv_json, list) else []

        # Verificar stock del producto solicitado
        match = next((item for item in inventario_lista if int(item.get('producto_id', -1)) == int(producto_id)), None)
        if not match or int(match.get('stock_disponible', 0)) < int(cantidad):
            return jsonify({"error": "Stock insuficiente o no registrado en inventario"}), 409  # 409 = conflicto (no se puede procesar)
    except Exception:
        return jsonify({"error": "Respuesta inválida de inventario"}), 502  # 502 = bad gateway

    # Crear pedido en BD
    try:
        pedido_id = db.crear(producto_id, cantidad, cliente)
        return jsonify({"pedido_id": pedido_id, "mensaje": "Pedido creado exitosamente"}), 201  # 201 = recurso creado
    except Exception as e:
        return jsonify({"error": f"No se pudo crear el pedido: {str(e)}"}), 500  # 500 = error interno

# DELETE: cancelar un pedido existente
@app.route('/pedidos/<int:pedido_id>', methods=['DELETE'])
@verificar_token
def cancelar_pedido(pedido_id):
    pedido = db.obtener_por_id(pedido_id)
    if pedido:
        eliminado = db.actualizar_estado(pedido_id, 'cancelado')
        if eliminado:
            return jsonify({"message": "Cancelado"})  # 200 OK
    return jsonify({"error": "No encontrado"}), 404  # 404 = pedido no existe

# Punto de entrada del microservicio
if __name__ == '__main__':
    print(f"Microservicio de {SERVICE_NAME.title()} con Retry")
    print(f"Puerto: {PORT}")
    print(f"Debug mode: {DEBUG}")
    app.run(debug=DEBUG, port=PORT)
