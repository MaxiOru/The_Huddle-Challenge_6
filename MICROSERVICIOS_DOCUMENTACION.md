**Microservicios Disponibles**

- **Productos** (Puerto 5001): catálogo de productos
- **Inventario** (Puerto 5002): Control de stock de productos
- **Pedidos** (Puerto 5003): pedidos con reintentos (Retry)

**Microservicio PRODUCTOS (Puerto 5001)**

* GET /productos
* GET /productos/1
* POST /productos  (requiere Authorization: Bearer `<token>`)
* DELETE /productos/1  (requiere Authorization: Bearer `<token>`)

**Microservicio INVENTARIO (Puerto 5002)**

* GET /inventario
* POST /inventario  (requiere Authorization: Bearer `<token>`)

**Microservicio PEDIDOS (Puerto 5003)**

* GET /pedidos  (requiere Authorization: Bearer `<token>`)
* POST /pedidos  (requiere Authorization: Bearer `<token>`)
* DELETE /pedidos/1  (requiere Authorization: Bearer `<token>`)

- **Comunicación**: `pedidos/http_retry.py` → **PRODUCTOS** y **INVENTARIO**
- **Flujo**:

  1. Verifica token de autenticación
  2. Valida datos requeridos (producto_id, cantidad, cliente)
  3. **COMUNICACIÓN EXTERNA**: Verifica producto en servicio PRODUCTOS (Retry)

  - Llama a `GET http://localhost:5001/productos/{producto_id}` (Retry)

  4. **COMUNICACIÓN EXTERNA**: Verifica stock en servicio INVENTARIO (Retry)

  - Llama a `GET http://localhost:5002/inventario` (Retry) y valida que `stock_disponible >= cantidad` para el `producto_id`

  5. Si pasa las validaciones, llama a `db.crear(producto_id, cantidad, cliente)`
  6. Retorna ID del pedido creado
- **Autenticación**: Sí, requiere Bearer Token en endpoints protegidos

---

## Comunicación Entre Microservicios

### Pedidos → Productos

- **Origen**: Microservicio PEDIDOS
- **Destino**: Microservicio PRODUCTOS
- **Endpoint**: `GET /productos/{id}`
- **Propósito**: Verificar que el producto existe antes de crear un pedido
- **Implementación**: Reintentos (Retry) en `http_retry.py`
- **Flujo**:
  ```
  POST /pedidos → Retry → GET /productos/{id} → Retry → GET /inventario → Crear pedido
  ```

### Retry (Reintentos)

- **Función**: Manejo de fallos transitorios al comunicar con PRODUCTOS e INVENTARIO
- **Lógica**: Hasta 3 intentos (retries=2) con backoff lineal (0.3s) y timeout por intento (3s por defecto)

---

## Prueba para Postman

Usa en los endpoints protegidos el header:

```
Authorization: Bearer penguin_secret_token
Content-Type: application/json
```

---

### PRODUCTOS (Puerto 5001)

**1. Listar todos los productos (SIN autenticación) - GET http://localhost:5001/productos**

**2. Obtener producto específico (SIN autenticación) - GET http://localhost:5001/productos/1**

**3. Crear producto (CON autenticación) - POST http://localhost:5001/productos**

{
  "nombre": "Producto Nuevo",
  "descripcion": "Descripción del producto",
  "precio": 29.99
}

**4. Eliminar producto (CON autenticación) - DELETE http://localhost:5001/productos/1**

---

### INVENTARIO (Puerto 5002)

**1. Obtener inventario completo (SIN autenticación) - GET http://localhost:5002/inventario**

**2. Crear/actualizar stock (CON autenticación) - POST http://localhost:5002/inventario**

{
  "producto_id": 1,
  "stock_disponible": 120
}

Nota: El token debe coincidir con `AUTH_TOKEN` definido en el `.env` del servicio correspondiente (por ejemplo, `penguin_secret_token`).

---

### PEDIDOS (Puerto 5003)

**1. Listar pedidos - GET http://localhost:5003/pedidos**

**2. Crear pedido (CON autenticación) - POST http://localhost:5003/pedidos**

{
  "producto_id": 1,
  "cantidad": 5,
  "cliente": "Juan Pérez"
}

**3. Cancelar pedido (CON autenticación) - DELETE http://localhost:5003/pedidos/1**

### Crear un pedido (flujo completo):

1. **Verificar productos disponibles**:

   ```http
   GET http://localhost:5001/productos
   ```
2. **Verificar stock**:

   ```http
   GET http://localhost:5002/inventario
   ```
3. **Crear pedido** (con comunicación automática a productos):

   ```http
   POST http://localhost:5003/pedidos
   Authorization: Bearer penguin_secret_token

   {
     "producto_id": 1,
     "cantidad": 3,
     "cliente": "María García"
   }
   ```
4. **Verificar pedido creado**:

   ```http
   GET http://localhost:5003/pedidos
   Authorization: Bearer penguin_secret_token
   ```
5. **Cancelar pedido (opcional)**:

   ```http
   DELETE http://localhost:5003/pedidos/1
   Authorization: Bearer penguin_secret_token
   ```
