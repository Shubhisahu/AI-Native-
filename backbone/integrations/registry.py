# All integrations register here. Adding a new one = one line.
from backbone.integrations.base import IntegrationBase
from backbone.integrations.apollo import ApolloIntegration

REGISTRY: dict[str, type[IntegrationBase]] = {
    "apollo": ApolloIntegration,
    # "clearbit": ClearbitIntegration,   # next integration, zero core changes
    # "bombora": BomboraIntegration,
}

def get_integration(provider: str) -> IntegrationBase:
    if provider not in REGISTRY:
        raise ValueError(f"Unknown integration provider: {provider}")
    return REGISTRY[provider]()
