"""Integration tests for the Books API.

Uses moto to spin up an in-process DynamoDB mock.  No AWS credentials or
network access are required — moto intercepts all boto3 calls.

These tests exercise the full request/response cycle:
  HTTP client  →  FastAPI router  →  DynamoDBService  →  (mocked) DynamoDB
"""
import os

import boto3
import pytest
from fastapi.testclient import TestClient
from moto import mock_aws

TABLE_NAME = "whitefox-books-api-books-test"

SAMPLE_BOOK = {
    "id": "/books/id1",
    "author": "/authors/id1",
    "name": "Fancy Tech",
    "note": "Awesome book for beginners in Fancy.",
    "serial": "C040102",
}


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture(scope="function")
def aws_env(monkeypatch):
    """Set fake AWS credentials so boto3 does not attempt real auth."""
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "testing")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "testing")
    monkeypatch.setenv("AWS_SECURITY_TOKEN", "testing")
    monkeypatch.setenv("AWS_SESSION_TOKEN", "testing")
    monkeypatch.setenv("AWS_DEFAULT_REGION", "ap-southeast-2")
    monkeypatch.setenv("DYNAMODB_TABLE", TABLE_NAME)


@pytest.fixture(scope="function")
def dynamodb_table(aws_env):
    """Create a real (moto-backed) DynamoDB table for the duration of the test."""
    with mock_aws():
        dynamodb = boto3.resource("dynamodb", region_name="ap-southeast-2")
        table = dynamodb.create_table(
            TableName=TABLE_NAME,
            KeySchema=[{"AttributeName": "id", "KeyType": "HASH"}],
            AttributeDefinitions=[{"AttributeName": "id", "AttributeType": "S"}],
            BillingMode="PAY_PER_REQUEST",
        )
        table.wait_until_exists()
        yield table


@pytest.fixture(scope="function")
def client(dynamodb_table):
    """Return a TestClient that talks to the FastAPI app backed by moto DynamoDB."""
    # Import app *inside* the moto context so the DynamoDBService picks up the mock
    from app.main import app

    with TestClient(app) as c:
        yield c


# ---------------------------------------------------------------------------
# Integration tests
# ---------------------------------------------------------------------------


class TestCreateBookIntegration:
    def test_create_book_returns_201(self, client):
        response = client.post("/api/books", json=SAMPLE_BOOK)
        assert response.status_code == 201

    def test_created_book_is_persisted(self, client, dynamodb_table):
        client.post("/api/books", json=SAMPLE_BOOK)

        item = dynamodb_table.get_item(Key={"id": "/books/id1"}).get("Item")
        assert item is not None
        assert item["name"] == "Fancy Tech"
        assert item["serial"] == "C040102"

    def test_create_book_returns_400_for_missing_fields(self, client):
        incomplete = {"id": "/books/id2", "author": "/authors/id2"}
        response = client.post("/api/books", json=incomplete)

        assert response.status_code == 400
        body = response.json()
        assert "errors" in body

    def test_create_book_returns_400_for_empty_body(self, client):
        response = client.post("/api/books", json={})
        assert response.status_code == 400


class TestGetBookIntegration:
    def test_get_existing_book_returns_200(self, client):
        client.post("/api/books", json=SAMPLE_BOOK)
        response = client.get("/api/books/id1")

        assert response.status_code == 200
        assert response.json() == SAMPLE_BOOK

    def test_get_nonexistent_book_returns_404(self, client):
        response = client.get("/api/books/does-not-exist")

        assert response.status_code == 404
        assert "/books/does-not-exist" in response.json()["detail"]

    def test_full_roundtrip_create_then_retrieve(self, client):
        """Create a book and immediately retrieve it — full happy-path scenario."""
        book = {
            "id": "/books/roundtrip1",
            "author": "/authors/a99",
            "name": "Roundtrip Test Book",
            "note": "Created and retrieved in one test.",
            "serial": "RT001",
        }

        post_response = client.post("/api/books", json=book)
        assert post_response.status_code == 201

        get_response = client.get("/api/books/roundtrip1")
        assert get_response.status_code == 200
        assert get_response.json() == book

    def test_multiple_books_are_independent(self, client):
        book_a = {**SAMPLE_BOOK, "id": "/books/a1", "name": "Book A", "serial": "SA1"}
        book_b = {**SAMPLE_BOOK, "id": "/books/b1", "name": "Book B", "serial": "SB1"}

        client.post("/api/books", json=book_a)
        client.post("/api/books", json=book_b)

        assert client.get("/api/books/a1").json()["name"] == "Book A"
        assert client.get("/api/books/b1").json()["name"] == "Book B"
