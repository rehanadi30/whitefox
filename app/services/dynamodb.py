import os
import boto3

from app.models import Book

_DEFAULT_TABLE = "whitefox-books-api-books-dev"


class DynamoDBService:
    def __init__(self, table_name: str = None):
        # Read env var lazily so monkeypatch / test fixtures take effect
        self.table_name = table_name or os.environ.get("DYNAMODB_TABLE", _DEFAULT_TABLE)
        endpoint_url = os.environ.get("DYNAMODB_ENDPOINT_URL")
        kwargs = {}
        if endpoint_url:
            kwargs["endpoint_url"] = endpoint_url
        dynamodb = boto3.resource("dynamodb", **kwargs)
        self.table = dynamodb.Table(self.table_name)

    def create_book(self, book: Book) -> None:
        self.table.put_item(Item=book.model_dump())

    def get_book(self, book_id: str) -> dict | None:
        full_id = f"/books/{book_id}"
        response = self.table.get_item(Key={"id": full_id})
        return response.get("Item")


def get_dynamodb_service() -> DynamoDBService:
    return DynamoDBService()
