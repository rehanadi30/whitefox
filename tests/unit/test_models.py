"""Unit tests for the Book Pydantic model."""
import pytest
from pydantic import ValidationError

from app.models import Book

VALID_DATA = {
    "id": "/books/id1",
    "author": "/authors/id1",
    "name": "Fancy Tech",
    "note": "Awesome book for beginners in Fancy.",
    "serial": "C040102",
}


class TestBookModel:
    def test_valid_book_is_accepted(self):
        book = Book(**VALID_DATA)
        assert book.id == "/books/id1"
        assert book.author == "/authors/id1"
        assert book.name == "Fancy Tech"
        assert book.note == "Awesome book for beginners in Fancy."
        assert book.serial == "C040102"

    def test_model_dump_returns_all_fields(self):
        book = Book(**VALID_DATA)
        dumped = book.model_dump()
        assert set(dumped.keys()) == {"id", "author", "name", "note", "serial"}

    @pytest.mark.parametrize("missing_field", ["id", "author", "name", "note", "serial"])
    def test_missing_field_raises_validation_error(self, missing_field):
        data = {k: v for k, v in VALID_DATA.items() if k != missing_field}
        with pytest.raises(ValidationError) as exc_info:
            Book(**data)
        errors = exc_info.value.errors()
        assert any(error["loc"][0] == missing_field for error in errors)

    def test_extra_fields_are_ignored(self):
        data = {**VALID_DATA, "unexpected": "value"}
        # Pydantic v2 ignores extra fields by default
        book = Book(**data)
        assert not hasattr(book, "unexpected")
