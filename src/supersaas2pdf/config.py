"""Settings and environment variable loading."""

import os

from dotenv import load_dotenv
from SuperSaaS.Client import Client


def load_config() -> None:
    """Load .env and configure the SuperSaaS SDK singleton.

    Raises SystemExit if required environment variables are missing.
    """
    load_dotenv()

    account_name = os.environ.get("SSS_API_ACCOUNT_NAME")
    api_key = os.environ.get("SSS_API_KEY")

    missing = []
    if not account_name:
        missing.append("SSS_API_ACCOUNT_NAME")
    if not api_key:
        missing.append("SSS_API_KEY")
    if missing:
        raise SystemExit(f"Missing required environment variables: {', '.join(missing)}")

    Client.configure(account_name=account_name, api_key=api_key)
