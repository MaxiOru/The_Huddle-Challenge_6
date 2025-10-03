"""
Microservicio de Productos
Gestiona el catálogo de productos (crear, listar, consultar, eliminar)
"""

# Importaciones necesarias
from flask import Flask, request, jsonify  # Framework web y utilidades para APIs REST
import os  # Para acceder a variables del sistema
from dotenv import load_dotenv  # Carga variables desde archivo .env
from functools import wraps  # Para crear decoradores que preservan metadatos de funciones
from database import ProductosDB  # Módulo personalizado para operaciones de base de datos

# Cargar configuración desde archivo .env
# Esto permite tener diferentes configuraciones sin modificar el código
load_dotenv()

# Crear instancia de la aplicación Flask
app = Flask(__name__)
# Configurar modo debug desde variable de entorno (convierte string a boolean)
app.config['DEBUG'] = os.getenv('DEBUG').lower() == 'true'


# Configuración del servicio obtenida desde variables de entorno
# Esto facilita el despliegue en diferentes ambientes (desarrollo, producción)
SERVICE_NAME = os.getenv('SERVICE_NAME')  # Nombre identificador del servicio
AUTH_TOKEN = os.getenv('AUTH_TOKEN')  # Token para autenticar peticiones protegidas
DB_PATH = os.getenv('DB_PATH')  # Ruta al archivo de base de datos SQLite
PORT = int(os.getenv('SERVICE_PORT'))  # Puerto donde correrá el servicio
DEBUG = os.getenv('DEBUG').lower() == 'true'

# Inicializar conexión a base de datos
# Se crea una única instancia que se reutilizará en todas las peticiones
db = ProductosDB(DB_PATH)

# Decorador para verificar autenticación en endpoints protegidos
# Los decoradores son funciones que modifican el comportamiento de otras funciones
def verificar_token(f):
    """
    Wrapper que valida el token de autorización antes de ejecutar la función
    Retorna error 401 si el token no es válido
    """
    @wraps(f)  # Preserva el nombre y documentación de la función original
    def decorador(*args, **kwargs):
        # Extraer token del header Authorization (formato: "Bearer TOKEN")
        token = request.headers.get('Authorization', '').replace('Bearer ', '')
        # Comparar con el token configurado en variables de entorno
        if token != AUTH_TOKEN:
            return jsonify({'error': 'Token inválido'}), 401
        # Si el token es válido, ejecutar la función original
        return f(*args, **kwargs)
    return decorador

# Endpoint para listar todos los productos
# GET /productos - No requiere autenticación (endpoint público)
@app.route('/productos', methods=['GET'])
def listar_productos():
    """
    Retorna un array JSON con todos los productos disponibles
    """
    try:
        # Obtener todos los productos desde la base de datos
        productos = db.obtener_todos()
        # Convertir objetos Producto a diccionarios para serializar a JSON
        # List comprehension: forma compacta de transformar listas
        return jsonify([p.to_dict() for p in productos])
    except Exception as e:
        # Capturar cualquier error y retornar código 500 (error del servidor)
        return jsonify({'error': str(e)}), 500


# Endpoint para obtener un producto específico por su ID
# GET /productos/123 - No requiere autenticación
@app.route('/productos/<int:id>', methods=['GET'])
def obtener_producto(id):
    """
    Busca un producto por su ID único
    Retorna 404 si no existe
    """
    try:
        # Buscar producto en la base de datos por ID
        producto = db.obtener_por_id(id)
        if producto:
            # Si existe, convertir a diccionario y retornar
            return jsonify(producto.to_dict())
        # Si no existe, retornar error 404 (recurso no encontrado)
        return jsonify({'error': 'Producto no encontrado'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# Endpoint para crear un nuevo producto
# POST /productos - Requiere autenticación mediante token
@app.route('/productos', methods=['POST'])
@verificar_token  # Decorador que valida el token antes de ejecutar
def crear_producto():
    """
    Crea un nuevo producto en la base de datos
    Requiere: nombre (obligatorio), precio (obligatorio), descripcion (opcional)
    """
    try:
        # Extraer datos JSON del cuerpo de la petición
        data = request.get_json()
        # Validar que existan los campos obligatorios
        if not data or not data.get('nombre') or not data.get('precio'):
            # Retornar error 400 (petición incorrecta) si faltan campos
            return jsonify({'error': 'Nombre y precio son requeridos'}), 400
        
        # Insertar producto en la base de datos
        # get('descripcion', '') usa string vacío si no se proporciona descripción
        id = db.crear(
            data['nombre'],
            data.get('descripcion', ''),  # Valor por defecto si no existe
            data['precio']
        )
        # Retornar código 201 (creado exitosamente) con el ID del nuevo producto
        return jsonify({'id': id, 'mensaje': 'Producto creado'}), 201
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# Endpoint para eliminar un producto
# DELETE /productos/123 - Requiere autenticación
@app.route('/productos/<int:id>', methods=['DELETE'])
@verificar_token  # Solo usuarios autenticados pueden eliminar
def eliminar_producto(id):
    """
    Elimina un producto de la base de datos por su ID
    Retorna 404 si el producto no existe
    """
    try:
        # Intentar eliminar el producto (retorna True si existía y se eliminó)
        eliminado = db.eliminar(id)
        if eliminado:
            # Eliminación exitosa, retornar código 200 (OK)
            return jsonify({'mensaje': 'Producto eliminado'})
        # Si no existía el producto, retornar 404
        return jsonify({'error': 'Producto no encontrado'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# Punto de entrada del programa
# Solo se ejecuta si el archivo se corre directamente (no si se importa)
if __name__ == '__main__':
    # Mostrar información del servicio en consola al iniciar
    print(f"Microservicio de {SERVICE_NAME.title()}")
    print(f"Puerto: {PORT}")
    print(f"Debug mode: {DEBUG}")
    # Iniciar servidor Flask con configuración del .env
    app.run(debug=DEBUG, port=PORT)