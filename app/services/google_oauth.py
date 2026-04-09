"""Google OAuth service for authentication."""
import httpx
from typing import Optional
from app.config import get_settings

settings = get_settings()


async def verify_google_token(token: str) -> Optional[dict]:
    """Verify Google OAuth token and return user info.
    
    Args:
        token: Google OAuth access token (not ID token)
        
    Returns:
        User info dict or None if invalid
    """
    try:
        # Use the access_token to get user info from Google
        async with httpx.AsyncClient() as client:
            response = await client.get(
                "https://www.googleapis.com/oauth2/v2/userinfo",
                headers={"Authorization": f"Bearer {token}"},
                timeout=10.0
            )
            
            if response.status_code == 200:
                data = response.json()
                return {
                    "email": data.get("email"),
                    "name": data.get("name"),
                    "picture": data.get("picture"),
                    "google_id": data.get("id"),
                }
            else:
                print(f"Google userinfo error: {response.status_code} - {response.text}")
    except Exception as e:
        print(f"Google token verification error: {e}")
    
    return None


def get_google_oauth_url() -> str:
    """Get Google OAuth authorization URL.
    
    Returns:
        URL for Google OAuth consent screen
    """
    client_id = settings.GOOGLE_CLIENT_ID
    redirect_uri = settings.GOOGLE_REDIRECT_URI or "http://localhost:5173/auth/callback"
    
    scopes = [
        "openid",
        "email",
        "profile",
    ]
    
    scope_string = "%20".join(scopes)
    
    url = (
        f"https://accounts.google.com/o/oauth2/v2/auth?"
        f"client_id={client_id}&"
        f"redirect_uri={redirect_uri}&"
        f"response_type=code&"
        f"scope={scope_string}&"
        f"access_type=offline&"
        f"prompt=consent"
    )
    
    return url


async def exchange_code_for_token(code: str) -> Optional[dict]:
    """Exchange authorization code for access token.
    
    Args:
        code: Authorization code from Google OAuth
        
    Returns:
        Token info or None if error
    """
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                "https://oauth2.googleapis.com/token",
                data={
                    "client_id": settings.GOOGLE_CLIENT_ID,
                    "client_secret": settings.GOOGLE_CLIENT_SECRET,
                    "code": code,
                    "grant_type": "authorization_code",
                    "redirect_uri": settings.GOOGLE_REDIRECT_URI or "http://localhost:5173/auth/callback",
                },
                timeout=10.0
            )
            
            if response.status_code == 200:
                return response.json()
    except Exception as e:
        print(f"Google token exchange error: {e}")
    
    return None
