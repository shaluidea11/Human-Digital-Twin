import urllib.parse
from datetime import datetime, timedelta
from typing import Dict, Optional

# In a real app, these would come from environment variables
OAUTH_CONFIG = {
    "sandbox": {
        "client_id": "sandbox-client-id",
        "client_secret": "sandbox-secret",
        "auth_url": "http://localhost:3000/sandbox/auth",  # Frontend route we will build
        "token_url": "mock://token",
        "scopes": "heart_rate,spo2,activity"
    },
    "fitbit": {
        "client_id": "FIXME_FITBIT_ID",
        "client_secret": "FIXME_FITBIT_SECRET",
        "auth_url": "https://www.fitbit.com/oauth2/authorize",
        "token_url": "https://api.fitbit.com/oauth2/token",
        "scopes": "heart_rate profile oxygen_saturation activity sleep"
    },
    "google": {
        "client_id": "FIXME_GOOGLE_ID", 
        "client_secret": "FIXME_GOOGLE_SECRET",
        "auth_url": "https://accounts.google.com/o/oauth2/v2/auth",
        "token_url": "https://oauth2.googleapis.com/token",
        "scopes": "https://www.googleapis.com/auth/fitness.activity.read https://www.googleapis.com/auth/fitness.body.read"
    }
}

class OAuthManager:
    """Manages OAuth flows for wearable providers."""
    
    def get_auth_url(self, provider: str, redirect_uri: str) -> str:
        """Generate authorization URL for the provider."""
        config = OAUTH_CONFIG.get(provider)
        if not config:
            raise ValueError(f"Unsupported provider: {provider}")
            
        params = {
            "client_id": config["client_id"],
            "response_type": "code",
            "scope": config["scopes"],
            "redirect_uri": redirect_uri,
            "state": "random_secure_state" # Should be random string in prod
        }
        
        # For Sandbox, we just redirect to our frontend page that simulates the 'Grant' screen
        if provider == "sandbox":
            # Direct redirect to callback to simulate "Auto-Grant"
            # In real life, this would be the Provider redirecting back to us
            return f"{params['redirect_uri']}?code=mock_sandbox_code&state={params['state']}"
            
        return f"{config['auth_url']}?{urllib.parse.urlencode(params)}"

    async def exchange_code(self, provider: str, code: str, redirect_uri: str) -> Dict:
        """Exchange auth code for access token."""
        config = OAUTH_CONFIG.get(provider)
        if not config:
            raise ValueError(f"Unsupported provider: {provider}")
            
        if provider == "sandbox":
            # Mock token exchange
            return {
                "access_token": f"sandbox_tk_{datetime.utcnow().timestamp()}",
                "refresh_token": "sandbox_refresh_token",
                "expires_in": 3600,
                "scope": config["scopes"]
            }
            
        # Real OAuth exchange would go here (using requests or httpx)
        # async with httpx.AsyncClient() as client:
        #    resp = await client.post(...)
        #    return resp.json()
        
        raise NotImplementedError("Real OAuth exchange not configured - missing credentials")

oauth_manager = OAuthManager()
