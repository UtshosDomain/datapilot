# DataPilot API Documentation

## Base URL

- **Development**: http://localhost:8000
- **Production**: https://api.datapilot.app (planned)

## Authentication

All authenticated endpoints require a Bearer token in the Authorization header:

```
Authorization: Bearer {access_token}
```

## Response Format

All responses are JSON with the following format:

### Success Response
```json
{
  "data": {...},
  "status": "success"
}
```

### Error Response
```json
{
  "detail": "Error message",
  "status": "error"
}
```

## Endpoints

### Health Check

#### GET /health
Check application health.

**Response:**
```json
{
  "status": "ok",
  "project": "DataPilot",
  "version": "0.1.0",
  "environment": "development"
}
```

#### GET /health/db
Check database health.

**Response:**
```json
{
  "database": "ok"
}
```

---

### Authentication

#### POST /api/v1/auth/register
Register a new user.

**Request Body:**
```json
{
  "email": "user@example.com",
  "password": "SecurePassword123!",
  "full_name": "John Doe"
}
```

**Response (201):**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer"
}
```

**Errors:**
- `400 Bad Request` - Email already exists or invalid data
- `422 Unprocessable Entity` - Invalid request format

---

#### POST /api/v1/auth/login
Authenticate a user and get access token.

**Request Body:**
```json
{
  "email": "user@example.com",
  "password": "SecurePassword123!"
}
```

**Response (200):**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer"
}
```

**Errors:**
- `401 Unauthorized` - Invalid email or password

---

#### POST /api/v1/auth/logout
Logout user (client-side operation - removes token).

**Response (200):**
```json
{
  "status": "logged_out"
}
```

---

## Rate Limiting

Rate limits may be applied in production:
- 50 analyses per day per user
- 1000 API calls per hour per user

Response headers will indicate remaining requests:
```
X-RateLimit-Limit: 1000
X-RateLimit-Remaining: 999
X-RateLimit-Reset: 1691234567
```

## Error Codes

| Code | Meaning |
|------|---------|
| 200 | OK - Request succeeded |
| 201 | Created - Resource created |
| 400 | Bad Request - Invalid input |
| 401 | Unauthorized - Missing or invalid token |
| 403 | Forbidden - Access denied |
| 404 | Not Found - Resource not found |
| 422 | Unprocessable Entity - Invalid request format |
| 500 | Internal Server Error - Server error |

## Upcoming Endpoints (Phase 2+)

- `POST /api/v1/datasets/upload` - Upload dataset
- `GET /api/v1/datasets` - List datasets
- `GET /api/v1/datasets/{id}` - Get dataset details
- `POST /api/v1/analyses` - Create analysis
- `GET /api/v1/analyses/{id}` - Get analysis results
- `POST /api/v1/conversations` - Start conversation
- `GET /api/v1/conversations/{id}` - Get conversation
- `POST /api/v1/reports` - Generate report

## SDK

A Python SDK will be available in Phase 2:

```python
from datapilot import DataPilot

client = DataPilot(api_key="sk_...")
dataset = client.datasets.upload("sales.csv")
analysis = client.analyze(dataset_id=dataset.id, question="Top products?")
```

## Changelog

### v0.1.0 (2026-08-11)
- Initial release
- Basic authentication (register, login, logout)
- Health check endpoints
