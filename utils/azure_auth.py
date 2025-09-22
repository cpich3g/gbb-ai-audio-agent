# src/utils/azure_auth.py
import os, logging, time
from functools import lru_cache
from azure.identity import DefaultAzureCredential, ManagedIdentityCredential

logging.getLogger("azure.identity").setLevel(logging.WARNING)


def _using_managed_identity() -> bool:
    # Container Apps / Functions / App Service MI signals
    return bool(
        os.getenv("AZURE_CLIENT_ID")
        or os.getenv("MSI_ENDPOINT")
        or os.getenv("IDENTITY_ENDPOINT")
    )


@lru_cache(maxsize=1)
def get_credential():
    if _using_managed_identity():
        return ManagedIdentityCredential(client_id=os.getenv("AZURE_CLIENT_ID"))
    # “prod-safe” DAC (only env + MI)
    return DefaultAzureCredential(
        exclude_environment_credential=False,
        exclude_managed_identity_credential=False,
        exclude_workload_identity_credential=True,
        exclude_shared_token_cache_credential=True,
        exclude_visual_studio_code_credential=True,
        exclude_cli_credential=True,
        exclude_powershell_credential=True,
        exclude_interactive_browser_credential=True,
    )


def get_bearer_token_provider(credential, scope: str, refresh_buffer: int = 60):
    """Return a callable that supplies a cached AAD bearer token for the given scope.

    The provider refreshes the token when it is missing or within `refresh_buffer`
    seconds of expiry to avoid mid-request expiration.

    Args:
        credential: Azure Identity credential implementing get_token.
        scope: Resource scope (e.g. "https://cognitiveservices.azure.com/.default").
        refresh_buffer: Seconds before expiry to proactively refresh.

    Returns:
        Callable[[], str]: Function returning a valid bearer token string.
    """
    cache = {"token": None, "expires_on": 0}

    def _provider() -> str:
        now = int(time.time())
        if cache["token"] is None or now >= cache["expires_on"] - refresh_buffer:
            tok = credential.get_token(scope)
            cache["token"] = tok.token
            cache["expires_on"] = getattr(tok, "expires_on", now + 300)
        return cache["token"]

    return _provider
