from strands.models import BedrockModel


def load_model() -> BedrockModel:
    """Return a low-cost Amazon Bedrock model for the TraceGuard demo agent."""
    return BedrockModel(model_id="amazon.nova-micro-v1:0")
