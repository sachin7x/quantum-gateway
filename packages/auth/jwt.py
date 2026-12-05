"""
JWT token handling for Quantum Gateway.
"""

import os
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from jose import jwt, JWTError
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa


def _read_secret(path: str) -> Optional[str]:
    """Read secret from file path."""
    # Handle file:// scheme
    if path.startswith("file://"):
        path = path[7:]
    try:
        with open(path, 'r') as f:
            content = f.read()
            # Don't strip - PEM files need their newlines
            return content
    except (FileNotFoundError, IOError, OSError) as e:
        print(f"Warning: Could not read secret from {path}: {e}")
        return None


def load_or_generate_keys():
    """Load RSA keys from environment, secret files, or generate new ones."""
    # Try environment variables first (could be file paths)
    private_key_pem = os.getenv("JWT_PRIVATE_KEY")
    public_key_pem = os.getenv("JWT_PUBLIC_KEY")
    
    # Try reading from file paths if they look like file paths
    if private_key_pem and (private_key_pem.startswith("file://") or private_key_pem.startswith("/")):
        private_key_pem = _read_secret(private_key_pem)
    if public_key_pem and (public_key_pem.startswith("file://") or public_key_pem.startswith("/")):
        public_key_pem = _read_secret(public_key_pem)
    
    # If we got PEM content from files/env, try to load them
    if private_key_pem and public_key_pem:
        try:
            private_key = serialization.load_pem_private_key(
                private_key_pem.encode(),
                password=None,
            )
            public_key = serialization.load_pem_public_key(
                public_key_pem.encode(),
            )
            return private_key, public_key, private_key_pem, public_key_pem
        except Exception as e:
            print(f"Warning: Failed to load keys from PEM: {e}")
    
    # Fallback: Generate new keys (for development only)
    print("Generating new RSA keys for development")
    private_key = rsa.generate_private_key(
        public_exponent=65537,
        key_size=2048,
    )
    public_key = private_key.public_key()
    
    private_key_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    ).decode()
    
    public_key_pem = public_key.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode()
    
    return private_key, public_key, private_key_pem, public_key_pem


PRIVATE_KEY, PUBLIC_KEY, PRIVATE_KEY_PEM, PUBLIC_KEY_PEM = load_or_generate_keys()

ALGORITHM = "RS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 15
REFRESH_TOKEN_EXPIRE_DAYS = 7


def create_access_token(data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
    """Create JWT access token."""
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire, "type": "access"})
    return jwt.encode(to_encode, PRIVATE_KEY_PEM, algorithm=ALGORITHM)


def create_refresh_token(data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
    """Create JWT refresh token."""
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS))
    to_encode.update({"exp": expire, "type": "refresh"})
    return jwt.encode(to_encode, PRIVATE_KEY_PEM, algorithm=ALGORITHM)


def decode_token(token: str) -> Optional[Dict[str, Any]]:
    """Decode and validate JWT token."""
    try:
        payload = jwt.decode(token, PUBLIC_KEY_PEM, algorithms=[ALGORITHM])
        return payload
    except JWTError:
        return None


def verify_token(token: str) -> Optional[Dict[str, Any]]:
    """Verify token and return payload if valid."""
    payload = decode_token(token)
    if not payload:
        return None
    if payload.get("type") not in ("access", "refresh"):
        return None
    return payload


def get_public_key_jwks() -> Dict[str, Any]:
    """Get public key in JWKS format."""
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.hazmat.primitives import serialization
    import base64
    
    if not isinstance(PUBLIC_KEY, rsa.RSAPublicKey):
        return {}
    
    numbers = PUBLIC_KEY.public_numbers()
    
    def int_to_base64url(value: int) -> str:
        byte_length = (value.bit_length() + 7) // 8
        return base64.urlsafe_b64encode(value.to_bytes(byte_length, "big")).decode().rstrip("=")
    
    return {
        "keys": [{
            "kty": "RSA",
            "use": "sig",
            "alg": "RS256",
            "kid": "quantum-gateway-1",
            "n": int_to_base64url(numbers.n),
            "e": int_to_base64url(numbers.e),
        }]
    }
