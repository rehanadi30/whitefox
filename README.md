# Whitefox Books API

A RESTful API for managing books, built with **FastAPI**, deployed to **AWS Lambda** via the **Serverless Framework**, backed by **AWS DynamoDB**, and exposed through **AWS API Gateway**.

Created by: Rehan Adi Satrya

---

## Table of Contents

- [Architecture](#architecture)
- [Project Structure](#project-structure)
- [Prerequisites](#prerequisites)
- [Local Development](#local-development)
- [Running Tests](#running-tests)
- [Deployment](#deployment)
- [API Reference](#api-reference)
- [Browser Access (CORS)](#browser-access-cors)

---

## Existing Endpoint

The following endpoint can be used for testing purposes:

[https://7vtujv3im9.execute-api.ap-southeast-2.amazonaws.com/api/](https://7vtujv3im9.execute-api.ap-southeast-2.amazonaws.com/api/)

Or, to open Swagger as interactive UI, use this

[https://7vtujv3im9.execute-api.ap-southeast-2.amazonaws.com/docs](https://7vtujv3im9.execute-api.ap-southeast-2.amazonaws.com/docs)

Or use redoc

[https://7vtujv3im9.execute-api.ap-southeast-2.amazonaws.com/redoc](https://7vtujv3im9.execute-api.ap-southeast-2.amazonaws.com/redoc)

## Architecture

```
Browser / curl / Postman
        │
        ▼
AWS API Gateway (HTTP API)
        │
        ▼
AWS Lambda  ←→  Mangum (ASGI adapter)
        │
        ▼
  FastAPI App
        │
        ▼
AWS DynamoDB (Books table)
```

[Mangum](https://mangum.io/) translates Lambda/API Gateway events into standard ASGI requests so the FastAPI app runs unchanged both locally and in Lambda.

---

## Project Structure

```
whitefox/
├── app/
│   ├── main.py              # FastAPI app, middleware, exception handlers
│   ├── models.py            # Pydantic request/response models
│   ├── routers/
│   │   └── books.py         # POST /api/books, GET /api/books/{id}
│   └── services/
│       └── dynamodb.py      # DynamoDB read/write operations
├── tests/
│   ├── unit/
│   │   ├── test_books_router.py   # Router tests (DynamoDB mocked)
│   │   └── test_models.py         # Pydantic model tests
│   └── integration/
│       └── test_books_integration.py  # Full-stack tests (moto DynamoDB)
├── handler.py               # Lambda entry point (Mangum wrapper)
├── serverless.yml           # Serverless Framework IaC
├── requirements.txt         # Runtime dependencies
└── requirements-dev.txt     # Development / test dependencies
```

---

## Prerequisites

| Tool | Version | Notes |
|------|---------|-------|
| Python | 3.11+ | |
| Node.js | 18+ | Required for Serverless Framework |
| AWS CLI | v2 | Configured with credentials for deployment |
| Docker | any | Required only for cross-platform Lambda packaging |

---

## Local Development

### 1. Create and activate a virtual environment

```bash
python -m venv .venv

# macOS / Linux
source .venv/bin/activate

# Windows (PowerShell)
.venv\Scripts\Activate.ps1
```

### 2. Install dependencies

```bash
pip install -r requirements-dev.txt
```

### 3. Run the API locally with Uvicorn

```bash
uvicorn app.main:app --reload --port 8000
```

The API is now available at `http://localhost:8000`.

#### Optional: point at a local DynamoDB instance

If you have [DynamoDB Local](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/DynamoDBLocal.html) running:

```bash
# Start DynamoDB Local (requires Java)
java -Djava.library.path=./DynamoDBLocal_lib -jar DynamoDBLocal.jar -sharedDb

# Tell the app to use it
export DYNAMODB_ENDPOINT_URL=http://localhost:8001
export DYNAMODB_TABLE=whitefox-books-api-books-dev
export AWS_DEFAULT_REGION=ap-southeast-2
export AWS_ACCESS_KEY_ID=local
export AWS_SECRET_ACCESS_KEY=local

# Create the table (one-time setup)
aws dynamodb create-table \
  --table-name whitefox-books-api-books-dev \
  --attribute-definitions AttributeName=id,AttributeType=S \
  --key-schema AttributeName=id,KeyType=HASH \
  --billing-mode PAY_PER_REQUEST \
  --endpoint-url http://localhost:8001

uvicorn app.main:app --reload --port 8000
```

---

## Running Tests

```bash
# All tests
pytest

# Unit tests only
pytest tests/unit/ -v

# Integration tests only
pytest tests/integration/ -v

# With coverage report
pip install pytest-cov
pytest --cov=app --cov-report=term-missing
```

> Tests run fully offline — no AWS credentials are needed.
> Unit tests mock the `DynamoDBService` with `unittest.mock`.
> Integration tests use [moto](https://docs.getmoto.org/) to emulate a real DynamoDB instance in-process.

---

## Deployment

### 1. Install Serverless Framework and plugins

```bash
npm install
```

### 2. Configure AWS credentials

```bash
aws configure
# or set AWS_ACCESS_KEY_ID / AWS_SECRET_ACCESS_KEY environment variables
```

### 3. Deploy

```bash
# Deploy to the default dev stage in ap-southeast-2
npx serverless deploy

# Deploy to a specific stage / region
npx serverless deploy --stage prod --region eu-west-1
```

The command output includes the base API URL, e.g.:

```
endpoint: https://7vtujv3im9.execute-api.ap-southeast-2.amazonaws.com
```

### 4. Remove the stack

```bash
npx serverless remove
```

> **Note:** The DynamoDB table has `DeletionPolicy: Retain` — it will not be deleted when the stack is removed.

---

## API Reference

### POST /api/books

Create a new book.

**Request**

```http
POST https://<api-gateway-url>/api/books
Content-Type: application/json

{
  "id": "/books/id1",
  "author": "/authors/id1",
  "name": "Fancy Tech",
  "note": "Awesome book for beginners in Fancy.",
  "serial": "C040102"
}
```

**Responses**

| Status | Condition |
|--------|-----------|
| `201 Created` | Book stored successfully |
| `400 Bad Request` | One or more fields are missing or invalid; body contains `errors` array |
| `500 Internal Server Error` | Unexpected server-side failure |

---

### GET /api/books/{id}

Retrieve a book by its short ID (the final path segment).

**Request**

```http
GET https://<api-gateway-url>/api/books/id1
```

**Responses**

| Status | Condition |
|--------|-----------|
| `200 OK` | Returns book JSON |
| `404 Not Found` | No book with that ID exists |
| `500 Internal Server Error` | Unexpected server-side failure |

**Success body**

```json
{
  "id": "/books/id1",
  "author": "/authors/id1",
  "name": "Fancy Tech",
  "note": "Awesome book for beginners in Fancy.",
  "serial": "C040102"
}
```

---

### Quick smoke test with curl

```bash
BASE=https://<api-gateway-url>

# Create
curl -s -X POST "$BASE/api/books" \
  -H "Content-Type: application/json" \
  -d '{"id":"/books/id1","author":"/authors/id1","name":"Fancy Tech","note":"Great book","serial":"C040102"}' \
  -w "\nHTTP %{http_code}\n"

# Retrieve
curl -s "$BASE/api/books/id1" -w "\nHTTP %{http_code}\n"

# Missing field — expect 400
curl -s -X POST "$BASE/api/books" \
  -H "Content-Type: application/json" \
  -d '{"id":"/books/id2","author":"/authors/id2"}' \
  -w "\nHTTP %{http_code}\n"

# Not found — expect 404
curl -s "$BASE/api/books/nobody" -w "\nHTTP %{http_code}\n"
```

---

## Browser Access (CORS)

The FastAPI app includes a `CORSMiddleware` configured to allow all origins, so the API can be called directly from any browser-based web application without a proxy:

```javascript
// Example: fetch from a browser app
const response = await fetch("https://<api-gateway-url>/api/books/id1");
const book = await response.json();
console.log(book);
```

No additional API Gateway CORS configuration is needed because Mangum forwards the CORS headers that FastAPI sets.

---

## Interactive API Docs

FastAPI exposes auto-generated Swagger UI and ReDoc when running locally:

- Swagger UI: [http://localhost:8000/docs](http://localhost:8000/docs)
- ReDoc: [http://localhost:8000/redoc](http://localhost:8000/redoc)

## Acknowledgement

I use an LLM to assist with writing comments and improving documentation.