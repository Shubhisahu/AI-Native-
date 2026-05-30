from abc import ABC, abstractmethod
from typing import Any, List, Dict

class IntegrationBase(ABC):
    provider_name: str          # e.g. "apollo"
    auth_type: str              # "oauth2" or "api_key"

    @abstractmethod
    async def authenticate(self, credentials: dict) -> dict:
        """Exchange credentials for tokens. Return token dict."""
        pass

    @abstractmethod
    async def refresh_token(self, credential_record) -> dict:
        """Refresh expired OAuth tokens. Return updated token dict."""
        pass

    @abstractmethod
    async def test_connection(self, credential_record) -> bool:
        """Ping the API to verify credentials are valid."""
        pass

    @abstractmethod
    async def search_accounts(self, icp: dict, limit: int = 25) -> List[Dict[str, Any]]:
        """Return accounts matching ICP criteria."""
        pass

    @abstractmethod
    async def enrich_contact(self, contact: dict) -> Dict[str, Any]:
        """Return enriched contact data given name + company domain."""
        pass

    @abstractmethod
    async def get_intent_signals(self, domain: str) -> List[Dict[str, Any]]:
        """Return intent signals for a given company domain."""
        pass

    def transform_account(self, raw: dict) -> Dict[str, Any]:
        """Map provider-specific fields to platform Account schema."""
        raise NotImplementedError("Each adapter must implement transform_account")

    def transform_contact(self, raw: dict) -> Dict[str, Any]:
        """Map provider-specific fields to platform Contact schema."""
        raise NotImplementedError("Each adapter must implement transform_contact")
