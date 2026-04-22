# E-Commerce Chat AI

API de e-commerce orientada a la venta de zapatos con asistencia conversacional impulsada por Google Gemini. El proyecto sigue una arquitectura por capas para separar reglas de negocio, casos de uso, acceso a datos e integracion con servicios externos.

## Descripcion del proyecto

Esta aplicacion permite:

- consultar el catalogo de productos
- obtener un producto por ID
- conversar con un asistente virtual que recomienda zapatos usando contexto conversacional
- almacenar historial de chat por sesion
- ejecutar la aplicacion localmente o dentro de Docker

## Caracteristicas principales

- arquitectura limpia por capas: `domain`, `application`, `infrastructure`
- validacion de datos con Pydantic
- persistencia con SQLite y SQLAlchemy
- integracion con Google Gemini (`gemini-2.5-flash`)
- API REST con FastAPI
- containerizacion con Docker y Docker Compose
- suite de tests automatizados con `pytest`
- cobertura de pruebas del 95%

## Arquitectura

```text
Cliente HTTP
    |
    v
FastAPI API Layer
src/infrastructure/api/main.py
    |
    v
Application Services
src/application/product_service.py
src/application/chat_service.py
    |
    v
Domain Layer
src/domain/entities.py
src/domain/repositories.py
src/domain/exceptions.py
    |
    v
Infrastructure Layer
Repositories SQLAlchemy
GeminiService
SQLite
```

### Capas

- `domain`: entidades, contratos y excepciones de negocio
- `application`: servicios de aplicacion y DTOs
- `infrastructure`: API, base de datos, repositorios y proveedor LLM

## Tecnologias utilizadas

- Python 3.14 en desarrollo local
- FastAPI
- SQLAlchemy
- Pydantic v2
- SQLite
- Google GenAI SDK
- Pytest
- Docker
- Docker Compose

## Instalacion

### Requisitos

- Python 3.14 o compatible para desarrollo local
- Docker Desktop opcional
- una clave de API de Gemini

### Entorno virtual

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

## Configuracion

Usa el archivo `.env` para las variables de entorno:

```env
GEMINI_API_KEY=tu_api_key_de_gemini
DATABASE_URL=sqlite:///./data/ecommerce_chat.db
ENVIRONMENT=development
```

Puedes partir de `.env.example`.

## Uso local

### Levantar la API

```bash
uvicorn src.infrastructure.api.main:app --reload
```

La aplicacion quedara disponible en:

- `http://127.0.0.1:8000`
- `http://127.0.0.1:8000/api`
- `http://127.0.0.1:8000/docs`

## Endpoints y ejemplos de uso

### `GET /`

Sirve la interfaz web principal para navegar el catalogo y usar el chat con IA.

```bash
curl http://127.0.0.1:8000/
```

### `GET /api`

Retorna informacion basica de la API.

```bash
curl http://127.0.0.1:8000/api
```

### `GET /products`

Lista todos los productos.

```bash
curl http://127.0.0.1:8000/products
```

### `GET /products/{product_id}`

Obtiene un producto por ID.

```bash
curl http://127.0.0.1:8000/products/1
```

### `POST /chat`

Procesa un mensaje y genera una respuesta del asistente.

```bash
curl -X POST http://127.0.0.1:8000/chat ^
  -H "Content-Type: application/json" ^
  -d "{\"session_id\":\"session-demo\",\"message\":\"Busco zapatos para correr 5 km\"}"
```

Ejemplo de respuesta:

```json
{
  "session_id": "session-demo",
  "user_message": "Busco zapatos para correr 5 km",
  "assistant_message": "Te recomiendo un modelo de running con buena amortiguacion...",
  "timestamp": "2026-04-21T17:00:00+00:00"
}
```

### `GET /chat/history/{session_id}`

Obtiene el historial de una sesion.

```bash
curl "http://127.0.0.1:8000/chat/history/session-demo?limit=10"
```

### `DELETE /chat/history/{session_id}`

Elimina el historial de una sesion.

```bash
curl -X DELETE http://127.0.0.1:8000/chat/history/session-demo
```

### `GET /health`

Health check de la API.

```bash
curl http://127.0.0.1:8000/health
```

## Docker

### Build manual

```bash
docker build -t ecommerce-chat-ai .
```

### Run manual

```bash
docker run -p 8000:8000 --env-file .env ecommerce-chat-ai
```

## Docker Compose

El proyecto incluye `docker-compose.yml` para desarrollo.

### Levantar servicios

```bash
docker compose up -d --build
```

### Ver estado

```bash
docker compose ps
```

### Ver logs

```bash
docker compose logs -f
```

### Detener servicios

```bash
docker compose down
```

## Testing

### Ejecutar tests

```bash
python -m pytest
```

### Cobertura

La configuracion de `pytest` ya incluye cobertura sobre `src/`.

Resultado validado actualmente:

- `55 passed`
- `95%` de cobertura total

## Estructura del proyecto

```text
e-commerce-chat-ai/
|-- src/
|   |-- application/
|   |   |-- chat_service.py
|   |   |-- dtos.py
|   |   `-- product_service.py
|   |-- domain/
|   |   |-- entities.py
|   |   |-- exceptions.py
|   |   `-- repositories.py
|   `-- infrastructure/
|       |-- api/
|       |   `-- main.py
|       |-- db/
|       |   |-- database.py
|       |   |-- init_data.py
|       |   `-- models.py
|       |-- llm_providers/
|       |   `-- gemini_service.py
|       `-- repositories/
|           |-- chat_repository.py
|           `-- product_repository.py
|-- tests/
|   |-- test_api.py
|   |-- test_entities.py
|   |-- test_infrastructure.py
|   `-- test_services.py
|-- evidencias/
|-- Dockerfile
|-- docker-compose.yml
|-- pyproject.toml
|-- requirements.txt
`-- README.md
```

## Evidencias

La carpeta `evidencias/` incluye capturas del funcionamiento del sistema y de los entregables solicitados:

- `01-swagger-ui.png`: documentacion automatica en Swagger UI
- `02-docker-logs.png`: logs de Docker con la aplicacion corriendo
- `03-docker-running.png`: contenedor activo en Docker Desktop
- `04-api-call-products.png`: llamada `GET /products` desde Insomnia
- `05-api-call-chat.png`: llamada `POST /chat` con respuesta de la IA
- `06-database.png`: base SQLite con productos cargados

## Estado del proyecto

El proyecto fue validado con:

- API FastAPI funcionando
- integracion real con Gemini probada
- Docker y Docker Compose verificados
- tests pasando
- cobertura superior al objetivo solicitado
