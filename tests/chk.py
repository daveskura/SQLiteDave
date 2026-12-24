import os
from dotenv import load_dotenv

load_dotenv()

api_token = os.getenv("PYPI_API_TOKEN")

if not api_token:
    raise ValueError("PYPI_API_TOKEN is not configured")