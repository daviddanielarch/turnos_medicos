import logging
from typing import Any, Dict, List, Optional

import jwt
import requests
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import User
from django.http import HttpRequest, JsonResponse
from django.utils.deprecation import MiddlewareMixin

UserModel = get_user_model()
logger = logging.getLogger(__name__)

# Seconds to wait for Auth0 before giving up on a call
AUTH0_TIMEOUT_SECONDS = 10

# Paths reachable without an Auth0 token
PUBLIC_PATHS = [
    "/admin/",
    "/login",
    "/auth/callback/",
    # The Reservar button of a push notification: its secret token is the
    # credential, since the service worker cannot log in to Auth0
    "/api/appointment/book/",
]


def is_public_path(path: str) -> bool:
    return any(path.startswith(public_path) for public_path in PUBLIC_PATHS)


class Auth0Middleware(MiddlewareMixin):
    """
    Middleware to handle Auth0 JWT token validation
    """

    def __init__(self, get_response: Any) -> None:
        super().__init__(get_response)
        self.auth0_domain: Optional[str] = getattr(settings, "AUTH0_DOMAIN", None)
        self.auth0_audience: Optional[str] = getattr(settings, "AUTH0_AUDIENCE", None)
        self.auth0_issuer: Optional[str] = getattr(settings, "AUTH0_ISSUER", None)
        self.auth0_client_id: Optional[str] = getattr(
            settings, "AUTH0_MANAGEMENT_CLIENT_ID", None
        )
        self.auth0_client_secret: Optional[str] = getattr(
            settings, "AUTH0_MANAGEMENT_CLIENT_SECRET", None
        )
        self.allowed_client_ids: List[str] = settings.AUTH0_ALLOWED_CLIENT_IDS

        if not all(
            [
                self.auth0_domain,
                self.auth0_audience,
                self.auth0_issuer,
                self.auth0_client_id,
                self.auth0_client_secret,
            ]
        ):
            raise ValueError(
                "AUTH0_DOMAIN, AUTH0_AUDIENCE, AUTH0_ISSUER, AUTH0_CLIENT_ID, and AUTH0_CLIENT_SECRET must be set in Django settings"
            )

        # New users' profiles come from here, whatever audience the app uses
        self.management_api_url = f"https://{self.auth0_domain}/api/v2/"

        # Caches Auth0's signing keys, refetching them when they expire or when
        # a token names a key it does not know (at most once every 30 seconds)
        self.jwks_client = jwt.PyJWKClient(
            f"https://{self.auth0_domain}/.well-known/jwks.json",
            timeout=AUTH0_TIMEOUT_SECONDS,
        )

    def process_request(self, request: HttpRequest) -> Optional[JsonResponse]:
        """
        Process the request and validate the Auth0 JWT token
        """
        # Skip authentication for certain paths (optional)
        if is_public_path(request.path):
            return None
        # Get the Authorization header
        auth_header = request.headers.get("Authorization")
        if not auth_header:
            return JsonResponse(
                {"error": "Authorization header is required"}, status=401
            )

        # Extract the token
        try:
            token = auth_header.split(" ")[1]  # Bearer <token>
        except IndexError:
            return JsonResponse(
                {"error": "Invalid authorization header format"}, status=401
            )

        # Validate the token
        try:
            payload = self._validate_token(token)
        except jwt.PyJWTError as e:
            # Anyone can send a bad token: not an error of ours
            logger.warning("Rejected Auth0 token: %s", e)
            return JsonResponse({"error": "Token validation failed."}, status=401)

        try:
            # The API is stateless: the token authenticates each request, so
            # no session is opened (django.contrib.auth.login would write one)
            request.user = self._get_or_create_user(payload)
            return None
        except Exception:
            logger.exception("Could not load the user of a valid Auth0 token")
            return JsonResponse({"error": "Token validation failed."}, status=401)

    def _validate_token(self, token: str) -> Dict[str, Any]:
        """
        Validate the JWT token using Auth0's public key
        """
        signing_key = self.jwks_client.get_signing_key_from_jwt(token)
        payload: Dict[str, Any] = jwt.decode(
            token,
            signing_key.key,
            algorithms=["RS256"],
            audience=self.auth0_audience,
            issuer=self.auth0_issuer,
            options={"require": ["exp", "iss", "aud", "sub"]},
        )
        # Any application of the tenant can get a token for the same audience
        if payload.get("azp") not in self.allowed_client_ids:
            raise jwt.InvalidTokenError("Token was issued to a client not allowed")
        return payload

    def _get_or_create_user(self, payload: Dict[str, Any]) -> User:
        """
        Get or create a Django user based on Auth0 user info
        """
        auth0_user_id = payload["sub"]

        try:
            user = User.objects.get(username=auth0_user_id)
        except User.DoesNotExist:
            user = self._create_user_from_auth0(auth0_user_id)

        return user

    def _get_auth0_user_data(self, user_id: str) -> Dict[str, Any]:
        """
        Fetch user data from Auth0 Management API
        """
        # Get management API token
        management_token = self._get_management_token()

        # Fetch user data from Auth0
        headers = {"Authorization": f"Bearer {management_token}"}
        url = f"{self.management_api_url}users/{user_id}"
        response = requests.get(url, headers=headers, timeout=AUTH0_TIMEOUT_SECONDS)

        response.raise_for_status()
        auth0_user_data: Dict[str, Any] = response.json()
        return auth0_user_data

    def _get_management_token(self) -> str:
        """
        Get Auth0 Management API token
        """
        token_url = f"https://{self.auth0_domain}/oauth/token"
        payload = {
            "client_id": self.auth0_client_id,
            "client_secret": self.auth0_client_secret,
            "audience": self.management_api_url,
            "grant_type": "client_credentials",
            "scope": "read:users",
        }

        response = requests.post(token_url, json=payload, timeout=AUTH0_TIMEOUT_SECONDS)
        response.raise_for_status()
        access_token: str = response.json()["access_token"]
        return access_token

    def _create_user_from_auth0(self, auth0_user_id: str) -> User:
        """
        Create a new Django user with Auth0 data
        """
        # Try to get full user data from Auth0
        auth0_user_data = self._get_auth0_user_data(auth0_user_id)
        email = auth0_user_data.get("email")
        name = auth0_user_data.get("name")
        given_name = auth0_user_data.get("given_name", "")
        family_name = auth0_user_data.get("family_name", "")
        nickname = auth0_user_data.get("nickname", "")

        # Use given_name/family_name if available, otherwise split name
        if given_name and family_name:
            first_name = given_name
            last_name = family_name
        elif name:
            name_parts = name.split(" ", 1)
            first_name = name_parts[0]
            last_name = name_parts[1] if len(name_parts) > 1 else ""
        else:
            first_name = nickname or ""
            last_name = ""

        user = User.objects.create_user(
            username=auth0_user_id,
            email=email,
            first_name=first_name,
            last_name=last_name,
            is_active=True,
        )

        return user
