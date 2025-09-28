# Microservicios – Sexto Reto (The Huddle)

## Estructura del proyecto

```
Sexto reto/
├─ README.md
├─ requirements.txt
├─ productos/
│  ├─ app.py                # API de Productos
│  ├─ database.py           # SQLite y modelo de productos
│  ├─ .env                  # Variables del servicio (local)
│  └─ .env.example          # Plantilla de variables
├─ inventario/
│  ├─ app.py                # API de Inventario
│  ├─ database.py           # SQLite y modelo de inventario
│  ├─ inventario.db         # Base local de inventario
│  ├─ .env                  # Variables del servicio (local)
│  └─ .env.example          # Plantilla de variables
└─ pedidos/
  ├─ app.py                # API de Pedidos
  ├─ database.py           # SQLite y modelo de pedidos
  ├─ http_retry.py         # Lógica de reintentos HTTP
  ├─ .env                  # Variables del servicio (local)
  └─ .env.example          # Plantilla de variables
```

Sistema simple de microservicios en Python/Flask que modela el núcleo de un e‑commerce:

- Productos: catálogo básico (CRUD parcial)
- Inventario: stock disponible por producto
- Pedidos: orquestación de pedidos con verificación de producto y stock, usando reintentos (retry)

Ideal para practicar arquitectura de microservicios, comunicación entre servicios y patrones de resiliencia.

---

## ¿Qué es y para qué sirve?

Este proyecto implementa 3 microservicios REST que colaboran entre sí:

- productos (puerto 5001): gestiona el catálogo
- inventario (puerto 5002): gestiona el stock
- pedidos (puerto 5003): crea/cancela pedidos y valida con los otros servicios

Sirve para:

- Aprender a separar responsabilidades por servicio
- Practicar comunicación entre servicios vía HTTP
- Implementar autenticación simple por Bearer Token
- Explorar reintentos (retry) con backoff ante fallos transitorios

---

## Arquitectura y flujo

Flujo al crear un pedido:

1) Pedidos recibe POST /pedidos con producto_id, cantidad y cliente
2) Verifica el producto en Productos
3) Verifica stock en Inventario
4) Si todo OK, persiste el pedido en su propia base

La comunicación externa usa reintentos con timeout y backoff (ver detalles abajo).

---

## Tecnologías

- Python 3.10+
- Flask
- SQLite (almacenamiento local por servicio)
- requests (HTTP entre servicios)
- python-dotenv (carga de variables desde .env)

---

## Configuración (variables .env)

Cada servicio carga su propio archivo `.env` desde su carpeta. Puedes copiar los ejemplos provistos:

- productos/.env.example → productos/.env
- inventario/.env.example → inventario/.env
- pedidos/.env.example → pedidos/.env

Variables por servicio:

Productos (5001):

- DEBUG=true|false
- SERVICE_NAME=productos
- AUTH_TOKEN=tu_token
- DB_PATH=productos.db
- SERVICE_PORT=5001

Inventario (5002):

- DEBUG=true|false
- SERVICE_NAME=inventario
- AUTH_TOKEN=tu_token
- DB_PATH=inventario.db
- SERVICE_PORT=5002

Pedidos (5003):

- DEBUG=true|false
- SERVICE_NAME=pedidos
- AUTH_TOKEN=tu_token
- DB_PATH=pedidos.db
- SERVICE_PORT=5003
- PRODUCTOS_SERVICE_URL=http://localhost:5001
- INVENTARIO_SERVICE_URL=http://localhost:5002

---

## Puesta en marcha (Windows PowerShell)

1) Crear y activar entorno virtual

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

2) Iniciar cada microservicio en su propia terminal (tres terminales):

Terminal 1 (productos):

```powershell
cd "productos"
python app.py
```

Terminal 2 (inventario):

```powershell
cd "inventario"
python app.py
```

Terminal 3 (pedidos):

```powershell
cd "pedidos"
python app.py
```

Los puertos por defecto son 5001, 5002 y 5003 respectivamente (configurables por .env).

---

## Endpoints principales

Productos (5001):

- GET /productos
- GET /productos/{id}
- POST /productos  (requiere Authorization: Bearer `<token>`)
- DELETE /productos/{id}  (requiere Authorization: Bearer `<token>`)

Inventario (5002):

- GET /inventario
- POST /inventario  (requiere Authorization: Bearer `<token>`)

Pedidos (5003):

- GET /pedidos  (requiere Authorization: Bearer `<token>`)
- POST /pedidos  (requiere Authorization: Bearer `<token>`)
- DELETE /pedidos/{id}  (requiere Authorization: Bearer `<token>`)

---

## Datos de ejemplo (seed)

Se cargan automáticamente en la primera ejecución:

Productos:

- 1: Remera — 60.000
- 2: Taza — 25.000
- 3: Stiker — 7.000

Inventario:

- producto_id 1 → stock 100
- producto_id 2 → stock 50
- producto_id 3 → stock 25

---

## Cómo usarlo con Postman

Puedes usar Postman (app de escritorio o extensión en VS Code). En todos los endpoints que requieren autenticación, agrega el header:

- Header: Authorization
- Valor: Bearer tu_token
- Header: Content-Type: application/json (para peticiones con body)

Ejemplos de requests:

1) Listar productos (sin autenticación)

- Método: GET
- URL: http://localhost:5001/productos

2) Obtener un producto por id (sin autenticación)

- Método: GET
- URL: http://localhost:5001/productos/1

3) Crear producto (requiere token)

- Método: POST
- URL: http://localhost:5001/productos
- Headers:
  - Authorization: Bearer tu_token
  - Content-Type: application/json
- Body (raw, JSON):

```
{
  "nombre": "Producto Nuevo",
  "descripcion": "Descripción del producto",
  "precio": 29.99
}
```

4) Ver inventario (sin autenticación)

- Método: GET
- URL: http://localhost:5002/inventario

5) Crear/actualizar stock (requiere token)

- Método: POST
- URL: http://localhost:5002/inventario
- Headers:
  - Authorization: Bearer tu_token
  - Content-Type: application/json
- Body (raw, JSON):

```
{
  "producto_id": 1,
  "stock_disponible": 120
}
```

6) Listar pedidos (requiere token)

- Método: GET
- URL: http://localhost:5003/pedidos
- Headers:
  - Authorization: Bearer tu_token

7) Crear pedido (requiere token)

- Método: POST
- URL: http://localhost:5003/pedidos
- Headers:
  - Authorization: Bearer tu_token
  - Content-Type: application/json
- Body (raw, JSON):

```
{
  "producto_id": 1,
  "cantidad": 3,
  "cliente": "Maria Garcia"
}
```

8) Cancelar pedido (requiere token)

- Método: DELETE
- URL: http://localhost:5003/pedidos/1
- Headers:
  - Authorization: Bearer tu_token

---

## Reintentos (retry) en Pedidos

Archivo: `pedidos/http_retry.py`

- Timeout por intento: 3.0s
- Reintentos: 2 (total 3 intentos)
- Backoff lineal: 0.3s
- Se aplica a las llamadas: GET Productos y GET Inventario

Mensajes en consola indicarán los reintentos y si se agotaron.

---

## Qué problema resuelve

- Separación clara de responsabilidades por dominio
- Validación cruzada de datos entre servicios
- Resiliencia básica frente a fallos transitorios
- Ejemplo práctico y mínimo de arquitectura de microservicios en Python

---
