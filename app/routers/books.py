from fastapi import APIRouter, Depends, HTTPException, Response
from fastapi.responses import JSONResponse

from app.models import Book
from app.services.dynamodb import DynamoDBService, get_dynamodb_service

router = APIRouter()

_SERVER_ERROR = {"detail": "An unexpected internal server error occurred."}


@router.post("/books", status_code=201)
def create_book(
    book: Book,
    service: DynamoDBService = Depends(get_dynamodb_service),
):
    try:
        service.create_book(book)
        return Response(status_code=201)
    except HTTPException:
        raise
    except Exception:
        return JSONResponse(status_code=500, content=_SERVER_ERROR)


@router.get("/books/{book_id}")
def get_book(
    book_id: str,
    service: DynamoDBService = Depends(get_dynamodb_service),
):
    try:
        book = service.get_book(book_id)
    except HTTPException:
        raise
    except Exception:
        return JSONResponse(status_code=500, content=_SERVER_ERROR)

    if book is None:
        raise HTTPException(
            status_code=404,
            detail=f"Book with id '/books/{book_id}' not found.",
        )
    return book
