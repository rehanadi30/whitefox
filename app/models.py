from pydantic import BaseModel, Field


class Book(BaseModel):
    id: str = Field(..., description="Book resource path, e.g. /books/id1")
    author: str = Field(..., description="Author resource path, e.g. /authors/id1")
    name: str = Field(..., description="Book title")
    note: str = Field(..., description="Short description of the book")
    serial: str = Field(..., description="Book serial number")
