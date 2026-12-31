"""Emergency recovery codes. Only salted hashes are stored, never the code itself."""

import hashlib
import hmac
import secrets

ITERATIONS = 310_000
# Letters and digits without look-alikes (0/O and 1/I are excluded).
_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def generate_recovery_code(groups: int = 4, group_length: int = 5) -> str:
    """Create a random code such as 'K7QWE-3HTPM-...'. Shown to the user once, at setup."""
    raw = "".join(secrets.choice(_ALPHABET) for _ in range(groups * group_length))
    return "-".join(raw[i:i + group_length] for i in range(0, len(raw), group_length))


def _normalise(code: str) -> str:
    """Ignore case, dashes and spaces so the code is easy to type correctly."""
    cleaned = "".join(ch for ch in code.upper() if ch.isalnum())
    if not cleaned:
        raise ValueError("The recovery code cannot be empty.")
    return cleaned


def hash_code(code: str, salt: bytes | None = None) -> tuple[str, str]:
    """Return (salt_hex, digest_hex) for storage."""
    salt = salt if salt is not None else secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", _normalise(code).encode("utf-8"), salt, ITERATIONS)
    return salt.hex(), digest.hex()


def verify_code(code: str, salt_hex: str, digest_hex: str) -> bool:
    _, digest = hash_code(code, bytes.fromhex(salt_hex))
    return hmac.compare_digest(digest, digest_hex)
