"""AWS Lambda entry point.

Mangum adapts the ASGI interface of the FastAPI app to the Lambda / API Gateway
event format so no changes are needed to the app code itself.
"""
from mangum import Mangum

from app.main import app

handler = Mangum(app, lifespan="off")
