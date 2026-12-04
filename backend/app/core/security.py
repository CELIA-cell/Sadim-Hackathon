"""Authentification simple par clé d'API + rôles (hackathon).

Profil 1 -> en-tête  X-API-Key: onboard-demo-key   (rôle "onboard")
Profil 2 -> en-tête  X-API-Key: earth-demo-key     (rôle "earth_medical")
Mettre AUTH_DISABLED=1 pour désactiver pendant le développement du frontend.
"""
from fastapi import Depends, HTTPException, Security, status
from fastapi.security import APIKeyHeader

from app.core.config import settings

api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


def get_role(api_key: str | None = Security(api_key_header)) -> str:
    if settings.AUTH_DISABLED:
        return "onboard"
    role = settings.API_KEYS.get(api_key or "")
    if role is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Clé API manquante ou invalide (en-tête X-API-Key).")
    return role


def require_roles(*allowed: str):
    def dependency(role: str = Depends(get_role)) -> str:
        if settings.AUTH_DISABLED:
            return allowed[0]
        if role not in allowed:
            raise HTTPException(status.HTTP_403_FORBIDDEN, f"Accès refusé pour le profil '{role}'.")
        return role

    return dependency


onboard_only = require_roles("onboard")
earth_only = require_roles("earth_medical")
any_profile = require_roles("onboard", "earth_medical")
