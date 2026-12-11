"""Login del administrador con Supabase Auth.

El frontend inicia sesión con Supabase y recibe un token (JWT): un texto firmado
que dice quién es el usuario y hasta cuándo vale. La API nunca ve contraseñas:
solo verifica que el token lo firmó Supabase (con su clave PÚBLICA), que no
venció, que es de este proyecto y que es del admin.
"""

import os
from functools import cache
from typing import Annotated, Any

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

AUDIENCIA = "authenticated"  # "aud" de los usuarios que iniciaron sesión
ALGORITMOS = ["ES256"]  # el de las claves de firma del proyecto (asimétricas)


def url_supabase() -> str:
    """https://<proyecto>.supabase.co, de la variable de entorno SUPABASE_URL."""
    url = os.environ.get("SUPABASE_URL", "").strip().rstrip("/")
    if not url:
        raise RuntimeError("Falta SUPABASE_URL. Revisa .env.example.")
    return url


def emisor_esperado() -> str:
    """El "iss" que deben traer los tokens de este proyecto."""
    return f"{url_supabase()}/auth/v1"


@cache
def _cliente_claves() -> jwt.PyJWKClient:
    # Descarga las claves públicas de Supabase y las guarda 10 minutos, para no
    # pedirlas en cada petición.
    return jwt.PyJWKClient(
        f"{emisor_esperado()}/.well-known/jwks.json", cache_keys=True, lifespan=600
    )


def clave_publica(token: str) -> Any:
    """La clave pública con la que se firmó el token (el token dice cuál usar)."""
    return _cliente_claves().get_signing_key_from_jwt(token).key


def verificar_token(token: str) -> dict[str, Any]:
    """Devuelve los datos del token si es válido; si no, lanza jwt.PyJWTError.

    jwt.decode revisa la firma, que no esté vencido (exp), que sea de este
    proyecto (iss) y de un usuario con sesión iniciada (aud).
    """
    return jwt.decode(
        token,
        clave_publica(token),
        algorithms=ALGORITMOS,
        audience=AUDIENCIA,
        issuer=emisor_esperado(),
        options={"require": ["exp", "iss", "aud", "sub"]},
    )


# Lee el encabezado "Authorization: Bearer <token>". auto_error=False: si falta,
# devuelve None y el mensaje de error lo damos nosotros.
_portador = HTTPBearer(auto_error=False)


def _no_autorizado(detalle: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detalle,
        headers={"WWW-Authenticate": "Bearer"},  # lo pide el estándar HTTP
    )


def admin_actual(
    credenciales: Annotated[HTTPAuthorizationCredentials | None, Depends(_portador)],
) -> str:
    """Dependencia de FastAPI: deja pasar solo al admin y devuelve su correo.

    401 = no hay sesión válida (falta el token, es falso o venció).
    403 = la sesión es válida, pero no es del admin.
    """
    if credenciales is None:
        raise _no_autorizado("Inicia sesión como administrador.")
    try:
        datos = verificar_token(credenciales.credentials)
    except jwt.PyJWKClientConnectionError as error:
        # No es culpa del usuario: no se pudo descargar la clave de Supabase.
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="No se pudo verificar la sesión. Intenta de nuevo.",
        ) from error
    except jwt.PyJWTError as error:
        raise _no_autorizado("La sesión no es válida o venció.") from error

    admin = os.environ.get("ADMIN_EMAIL", "").strip().lower()
    email = str(datos.get("email", "")).strip().lower()
    if not admin or email != admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Esta cuenta no es de administrador.",
        )
    return email
