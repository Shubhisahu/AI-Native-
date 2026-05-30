from datetime import datetime, timedelta
import os
import logging
from typing import Optional
from cryptography.fernet import Fernet
from sqlalchemy import select, update

from backbone.db.models import IntegrationCredential, CredentialStatus

logger = logging.getLogger("oauth_manager")

# Standard fallback key for development if ENCRYPTION_KEY is not defined in env
DEV_KEY = Fernet.generate_key().decode()

def _get_fernet() -> Fernet:
    key_str = os.getenv("ENCRYPTION_KEY", DEV_KEY)
    try:
        return Fernet(key_str.encode())
    except Exception as e:
        logger.warning(f"Invalid ENCRYPTION_KEY provided, falling back to dynamic dev key: {e}")
        return Fernet(DEV_KEY.encode())

def encrypt_token(token: Optional[str]) -> Optional[str]:
    if not token:
        return None
    fernet = _get_fernet()
    return fernet.encrypt(token.encode()).decode()

def decrypt_token(encrypted_token: Optional[str]) -> Optional[str]:
    if not encrypted_token:
        return None
    fernet = _get_fernet()
    try:
        return fernet.decrypt(encrypted_token.encode()).decode()
    except Exception as e:
        logger.error(f"Failed to decrypt token: {e}")
        return encrypted_token  # Fallback to raw if not encrypted (helps in debug/test environments)

async def get_valid_api_key(tenant_id, provider: str, session) -> Optional[str]:
    """
    Fetch an active credential from the database, perform automatic refresh if within 5 mins
    of expiry, decrypt the secret key, and return the raw token.
    """
    # Enforce multi-tenancy bounds on credential fetching
    stmt = select(IntegrationCredential).where(
        IntegrationCredential.tenant_id == tenant_id,
        IntegrationCredential.provider == provider
    )
    res = await session.execute(stmt)
    cred = res.scalar_one_or_none()
    
    if not cred:
        logger.info(f"No credential found for tenant {tenant_id} and provider {provider}.")
        return None
        
    if cred.status != CredentialStatus.connected:
        logger.warning(f"Credential for {provider} is in status {cred.status}. Skipping API call.")
        return None

    # Check for OAuth token expiration (Auto-refresh 5 minutes before expiry)
    if cred.token_expires_at and cred.refresh_token_encrypted:
        now = datetime.utcnow()
        if now + timedelta(minutes=5) >= cred.token_expires_at:
            logger.info(f"Token for {provider} is expiring soon ({cred.token_expires_at}). Triggering auto-refresh...")
            try:
                # Decrypt refresh token
                raw_refresh = decrypt_token(cred.refresh_token_encrypted)
                
                # Retrieve integration class to trigger active refresh
                from backbone.integrations.registry import get_integration
                adapter = get_integration(provider)
                
                # Request new token
                refresh_data = await adapter.refresh_token(cred)
                
                # Encrypt new credentials and update DB
                cred.access_token_encrypted = encrypt_token(refresh_data.get("access_token"))
                if refresh_data.get("refresh_token"):
                    cred.refresh_token_encrypted = encrypt_token(refresh_data.get("refresh_token"))
                if refresh_data.get("expires_in"):
                    cred.token_expires_at = datetime.utcnow() + timedelta(seconds=int(refresh_data["expires_in"]))
                
                await session.flush()
                logger.info(f"Successfully auto-refreshed token for {provider}.")
            except Exception as e:
                logger.error(f"Auto-refresh failed for {provider}: {e}")
                cred.status = CredentialStatus.error
                await session.flush()
                return None

    # Decrypt access token and return
    return decrypt_token(cred.access_token_encrypted)
