"""Authentication: OIDC bearer tokens (RS256 via JWKS) or, in demo mode, locally signed HS256 tokens.

The token proves *who* the caller is (issuer + subject + tenant). Roles and department are
then read from the user record, never from free text and never from unverified claims.
"""
from __future__ import annotations

import time
from dataclasses import dataclass

import jwt

from ..config import Settings

DEMO_ISSUER = "urn:knowledge-agent:demo"
DEMO_AUDIENCE = "knowledge-agent"


class AuthError(Exception):
    pass


@dataclass(frozen=True)
class Identity:
    tenant_id: str
    subject: str  # user id in the user store


class Authenticator:
    def __init__(self, settings: Settings):
        self.s = settings
        self._jwks = jwt.PyJWKClient(settings.oidc_jwks_url) if settings.oidc_jwks_url else None

    def issue_demo_token(self, tenant_id: str, user_id: str) -> str:
        if not self.s.demo_mode:
            raise AuthError("demo login disabled")
        now = int(time.time())
        claims = {"iss": DEMO_ISSUER, "aud": DEMO_AUDIENCE, "sub": user_id, "tenant": tenant_id, "iat": now, "exp": now + self.s.token_ttl_seconds}
        return jwt.encode(claims, self.s.demo_signing_key, algorithm="HS256")

    def verify(self, token: str) -> Identity:
        try:
            unverified = jwt.decode(token, options={"verify_signature": False})
        except jwt.PyJWTError as e:
            raise AuthError("malformed token") from e
        try:
            if unverified.get("iss") == DEMO_ISSUER:
                if not self.s.demo_mode:
                    raise AuthError("demo tokens disabled")
                claims = jwt.decode(token, self.s.demo_signing_key, algorithms=["HS256"], audience=DEMO_AUDIENCE, issuer=DEMO_ISSUER)
                tenant = claims["tenant"]
            else:
                if not self._jwks or not self.s.oidc_issuer:
                    raise AuthError("OIDC not configured")
                key = self._jwks.get_signing_key_from_jwt(token).key
                claims = jwt.decode(token, key, algorithms=["RS256", "ES256"], audience=self.s.oidc_audience, issuer=self.s.oidc_issuer)
                tenant = claims.get(self.s.oidc_tenant_claim)
        except jwt.PyJWTError as e:
            raise AuthError("invalid token") from e
        if not tenant or not claims.get("sub"):
            raise AuthError("token missing tenant or subject")
        return Identity(tenant_id=str(tenant), subject=str(claims["sub"]))
