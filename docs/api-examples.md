# API examples (`/api/v1`)

All examples assume `Authorization: Bearer <token>` except signup/health.

## Signup & login

```http
POST /api/v1/auth/signup
Content-Type: application/json

{"email":"analyst@example.com","password":"long-password","full_name":"Analyst"}
```

```http
POST /api/v1/auth/login
Content-Type: application/json

{"email":"admin@example.com","password":"ChangeMeAdmin!123"}
```

Response:

```json
{"access_token":"...","token_type":"bearer"}
```

## Dashboard data

```http
GET /api/v1/benchmarks/current
GET /api/v1/gas/current?grade=REGULAR
GET /api/v1/map/states?grade=REGULAR
GET /api/v1/benchmarks/movers?grade=REGULAR&window_days=7
```

## Trends

```http
GET /api/v1/gas/historical?state=TN&grade=REGULAR
GET /api/v1/benchmarks/historical?code=WTI
GET /api/v1/gas/compare/crude-vs-state?state=TN&grade=REGULAR&benchmark=WTI
```

## Alerts

```http
GET /api/v1/alerts/rules
POST /api/v1/alerts/rules
Content-Type: application/json

{
  "name": "TN regular ceiling",
  "rule_type": "threshold_state_price",
  "config": {"state_postal":"TN","grade":"REGULAR","max_price_per_gallon":"4.50"},
  "is_enabled": true
}
```

## Admin

```http
GET /api/v1/admin/users/pending
POST /api/v1/admin/users/42/approve
POST /api/v1/admin/users/42/reject
```

## Ops

```http
POST /api/v1/jobs/ingestion/trigger?provider_code=eia
GET /api/v1/jobs/ingestion?page=1&page_size=25
```
