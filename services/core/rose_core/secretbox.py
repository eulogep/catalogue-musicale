"""Chiffrement des secrets au repos (jetons ChatGPT) avec Fernet (AES-128-CBC + HMAC-SHA256, bibliothèque cryptography).

La clé vient de ROSE_SECRETS_KEY (générée par ``python -m rose_core.secretbox``), jamais de la base ni du dépôt.
Sans clé, Rose Core refuse de conserver un secret (rien n'est stocké en clair).
"""
from __future__ import annotations

import os

from cryptography.fernet import Fernet, InvalidToken


class SecretsUnavailable(Exception):
    pass


class SecretBox:
    def __init__(self, key: str | None = None):
        key = key if key is not None else os.environ.get("ROSE_SECRETS_KEY", "")
        try:
            self._f = Fernet(key.encode()) if key else None
        except (ValueError, TypeError):
            raise SecretsUnavailable("ROSE_SECRETS_KEY invalide (générer avec : python -m rose_core.secretbox)") from None

    @property
    def available(self) -> bool:
        return self._f is not None

    def seal(self, plaintext: str) -> bytes:
        if self._f is None:
            raise SecretsUnavailable("ROSE_SECRETS_KEY absente : impossible de conserver ce secret chiffré")
        return self._f.encrypt(plaintext.encode())

    def open(self, blob: bytes) -> str:
        if self._f is None:
            raise SecretsUnavailable("ROSE_SECRETS_KEY absente")
        try:
            return self._f.decrypt(blob).decode()
        except InvalidToken:
            raise SecretsUnavailable("secret illisible (clé changée ?)") from None


if __name__ == "__main__":
    print(Fernet.generate_key().decode())
