"""Unit tests for the /api/books routes.

DynamoDB is replaced with a MagicMock so these tests run entirely in-process
with no AWS credentials or network access required.
"""
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.models import Book
from app.services.dynamodb import DynamoDBService, get_dynamodb_service

SAMPLE_BOOK = {
    "id": "/books/id1",
    "author": "/authors/id1",
    "name": "Fancy Tech",
    "note": "Awesome book for beginners in Fancy.",
    "serial": "C040102",
}


@pytest.fixture
def mock_service():
    return MagicMock(spec=DynamoDBService)


@pytest.fixture
def client(mock_service):
    app.dependency_overrides[get_dynamodb_service] = lambda: mock_service
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# POST /api/books
# ---------------------------------------------------------------------------


class TestCreateBook:
    def test_returns_201_on_success(self, client, mock_service):
        response = client.post("/api/books", json=SAMPLE_BOOK)

        assert response.status_code == 201
        mock_service.create_book.assert_called_once_with(Book(**SAMPLE_BOOK))

    def test_returns_400_when_field_missing(self, client, mock_service):
        incomplete = {k: v for k, v in SAMPLE_BOOK.items() if k != "serial"}
        response = client.post("/api/books", json=incomplete)

        assert response.status_code == 400
        body = response.json()
        assert "errors" in body
        assert any("serial" in err for err in body["errors"])
        mock_service.create_book.assert_not_called()

    def test_returns_400_when_body_is_empty(self, client, mock_service):
        response = client.post("/api/books", json={})

        assert response.status_code == 400
        body = response.json()
        assert "errors" in body
        assert len(body["errors"]) == len(SAMPLE_BOOK)  # all fields missing

    def test_returns_400_when_multiple_fields_missing(self, client, mock_service):
        partial = {"id": "/books/id1", "author": "/authors/id1"}
        response = client.post("/api/books", json=partial)

        assert response.status_code == 400
        body = response.json()
        missing_fields = {"name", "note", "serial"}
        reported_fields = {err.split("'")[1] for err in body["errors"]}
        assert missing_fields == reported_fields

    def test_returns_500_when_service_raises(self, client, mock_service):
        mock_service.create_book.side_effect = RuntimeError("DynamoDB unavailable")
        response = client.post("/api/books", json=SAMPLE_BOOK)

        assert response.status_code == 500
        assert "internal server error" in response.json()["detail"].lower()

    def test_content_type_must_be_json(self, client, mock_service):
        response = client.post(
            "/api/books",
            data="not json",
            headers={"Content-Type": "text/plain"},
        )
        assert response.status_code in (400, 422)


# ---------------------------------------------------------------------------
# GET /api/books/{book_id}
# ---------------------------------------------------------------------------


class TestGetBook:
    def test_returns_200_with_book_data(self, client, mock_service):
        mock_service.get_book.return_value = SAMPLE_BOOK
        response = client.get("/api/books/id1")

        assert response.status_code == 200
        assert response.json() == SAMPLE_BOOK
        mock_service.get_book.assert_called_once_with("id1")

    def test_returns_404_when_book_not_found(self, client, mock_service):
        mock_service.get_book.return_value = None
        response = client.get("/api/books/nonexistent")

        assert response.status_code == 404
        assert "/books/nonexistent" in response.json()["detail"]

    def test_returns_500_when_service_raises(self, client, mock_service):
        mock_service.get_book.side_effect = RuntimeError("DynamoDB unavailable")
        response = client.get("/api/books/id1")

        assert response.status_code == 500
        assert "internal server error" in response.json()["detail"].lower()

    def test_book_id_is_passed_verbatim(self, client, mock_service):
        mock_service.get_book.return_value = None
        client.get("/api/books/some-complex_id.123")

        mock_service.get_book.assert_called_once_with("some-complex_id.123")
