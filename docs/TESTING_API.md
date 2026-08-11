# Testing API endpoints

You can test these endpoints manually using curl, Postman, or the interactive docs at http://localhost:8000/docs

## Health Check

```bash
curl http://localhost:8000/health
```

Response:
```json
{
  "status": "ok",
  "project": "DataPilot",
  "version": "0.1.0",
  "environment": "development"
}
```

## Register New User

```bash
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "password": "SecurePassword123!",
    "full_name": "John Doe"
  }'
```

Response:
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer"
}
```

## Login

```bash
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "password": "SecurePassword123!"
  }'
```

Response:
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer"
}
```

## Logout

```bash
curl -X POST http://localhost:8000/api/v1/auth/logout
```

Response:
```json
{
  "status": "logged_out"}
```

## Using Token

Use the access_token from login/register for protected endpoints:

```bash
curl -X GET http://localhost:8000/api/v1/me \
  -H "Authorization: Bearer {access_token}"
```
