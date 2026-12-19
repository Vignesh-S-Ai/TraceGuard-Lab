import json
import os
from functools import lru_cache


def _gemini_api_key():
    """Load Gemini credentials from process environment or AWS Secrets Manager."""
    api_key = os.getenv("GEMINI_API_KEY")
    if api_key:
        return api_key

    secret_id = os.getenv("TRACEGUARD_GEMINI_SECRET_ID")
    if not secret_id:
        raise RuntimeError(
            "Set GEMINI_API_KEY or TRACEGUARD_GEMINI_SECRET_ID for Gemini inference."
        )

    import boto3

    region = os.getenv("AWS_REGION", "ap-south-1")
    response = boto3.client("secretsmanager", region_name=region).get_secret_value(
        SecretId=secret_id
    )
    secret_string = response.get("SecretString")
    if not secret_string:
        raise RuntimeError("The configured Gemini secret has no SecretString value.")

    try:
        payload = json.loads(secret_string)
    except json.JSONDecodeError:
        payload = None

    if isinstance(payload, dict):
        api_key = payload.get("GEMINI_API_KEY") or payload.get("api_key")
    else:
        api_key = secret_string

    if not isinstance(api_key, str) or not api_key.strip():
        raise RuntimeError("The configured Gemini secret does not contain an API key.")
    return api_key


def load_model():
    """Build the configured Strands model without leaking provider details into agent logic."""
    provider = os.getenv("TRACEGUARD_LLM_PROVIDER", "gemini").strip().lower()

    if provider == "gemini":
        from strands.models import GeminiModel

        return GeminiModel(
            model_id=os.getenv("TRACEGUARD_GEMINI_MODEL_ID", "gemini-3.5-flash-lite"),
            client_args={"api_key": _gemini_api_key()},
        )

    if provider == "bedrock":
        from strands.models import BedrockModel

        return BedrockModel(
            model_id=os.getenv("TRACEGUARD_BEDROCK_MODEL_ID", "amazon.nova-micro-v1:0"),
            region_name=os.getenv("AWS_REGION", "ap-south-1"),
        )

    raise RuntimeError(
        f"Unsupported TRACEGUARD_LLM_PROVIDER={provider!r}. Choose 'gemini' or 'bedrock'."
    )
