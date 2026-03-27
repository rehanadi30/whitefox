from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException
from fastapi.exception_handlers import http_exception_handler

from app.routers import books

app = FastAPI(
    title="Books API",
    description="REST API for managing books, deployed on AWS Lambda + DynamoDB.",
    version="1.0.0",
)

# CORS — enables direct access from browser-based web apps (bonus requirement)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)

app.include_router(books.router, prefix="/api")


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Return HTTP 400 with field-level detail when request payload is invalid."""
    messages = []
    for error in exc.errors():
        loc = " -> ".join(str(part) for part in error["loc"] if part != "body")
        messages.append(f"'{loc}': {error['msg']}")
    return JSONResponse(
        status_code=400,
        content={
            "detail": "Bad Request: one or more required fields are missing or invalid.",
            "errors": messages,
        },
    )


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Pass HTTP exceptions through; convert everything else to HTTP 500."""
    if isinstance(exc, StarletteHTTPException):
        return await http_exception_handler(request, exc)
    return JSONResponse(
        status_code=500,
        content={"detail": "An unexpected internal server error occurred."},
    )
