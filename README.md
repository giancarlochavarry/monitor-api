# Monitor API

API REST para monitoreo de dispositivos corporativos Android.

## Stack

- **Python 3.12+** / **FastAPI**
- **PostgreSQL** con SQLAlchemy asíncrono
- **JWT** para autenticación
- **Alembic** para migraciones

## Requisitos

- Python 3.12+
- PostgreSQL 16+
- Docker (opcional)

## Quick Start

```bash
# 1. Clonar e instalar dependencias
pip install -r requirements.txt

# 2. Copiar y configurar variables de entorno
cp .env.example .env
# Editar DATABASE_URL, SECRET_KEY, etc.

# 3. Iniciar PostgreSQL (o con Docker)
docker compose up -d db

# 4. Crear tablas (primera vez se crean automáticamente al iniciar)
# O usar Alembic:
# alembic upgrade head

# 5. Iniciar servidor
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## Con Docker

```bash
docker compose up --build
```

## Documentación interactiva

- Swagger: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## Estructura del proyecto

```
monitor-api/
├── app/
│   ├── main.py              # Entry point FastAPI
│   ├── config.py            # Configuración (env vars)
│   ├── database.py          # Conexión PostgreSQL asíncrona
│   ├── models/              # SQLAlchemy models
│   │   ├── user.py
│   │   ├── device.py
│   │   ├── location.py
│   │   ├── usage.py
│   │   ├── screenshot.py
│   │   ├── camera_image.py
│   │   ├── call_record.py
│   │   ├── browser_history.py
│   │   ├── whatsapp_chat.py
│   │   └── alert.py
│   ├── schemas/             # Pydantic schemas (request/response)
│   ├── routers/             # Endpoints
│   │   ├── auth.py          # /api/auth/*
│   │   ├── devices.py       # /api/devices/*
│   │   ├── monitoring.py    # /api/devices/:id/{location,usage,screenshots,camera,calls,browser}
│   │   ├── whatsapp.py      # /api/devices/:id/whatsapp/*
│   │   ├── alerts.py        # /api/devices/:id/alerts/*
│   │   └── dashboard.py     # /api/dashboard/*
│   ├── services/            # Lógica de negocio
│   └── utils/               # Utilidades (deps, etc)
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
└── .env.example
```

## Endpoints principales

### Autenticación
| Método | Ruta | Descripción |
|--------|------|-------------|
| POST | `/api/auth/login` | Login (JWT) |
| POST | `/api/auth/register` | Crear usuario (admin) |
| GET | `/api/auth/me` | Perfil actual |

### Dispositivos
| Método | Ruta | Descripción |
|--------|------|-------------|
| GET | `/api/devices` | Listar dispositivos |
| GET | `/api/devices/:id` | Detalle + stats |
| POST | `/api/devices/register` | Registrar dispositivo |
| PATCH | `/api/devices/:id` | Actualizar dispositivo |

### Monitoreo (datos enviados por el APK)
| Método | Ruta | Descripción |
|--------|------|-------------|
| POST/GET | `/api/devices/:id/location` | Ubicación GPS |
| POST/GET | `/api/devices/:id/usage` | Uso de apps |
| POST/GET | `/api/devices/:id/screenshots` | Screenshots + OCR |
| POST/GET | `/api/devices/:id/camera` | Fotos cámara |
| POST/GET | `/api/devices/:id/calls` | Registro llamadas |
| POST/GET | `/api/devices/:id/browser` | Historial navegación |

### WhatsApp
| Método | Ruta | Descripción |
|--------|------|-------------|
| GET | `/api/devices/:id/whatsapp/chats` | Chats detectados |
| GET | `/api/devices/:id/whatsapp/chats/:chat_id` | Mensajes de un chat |
| POST | `/api/devices/:id/whatsapp/ocr` | Ingestar datos OCR |

### Dashboard
| Método | Ruta | Descripción |
|--------|------|-------------|
| GET | `/api/dashboard/summary` | Resumen general |
