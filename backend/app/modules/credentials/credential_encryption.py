import base64
import hashlib
import os

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from fastapi import HTTPException, status


class CredentialEncryption:
    def __init__(self, master_key_b64: str, key_id: str) -> None:
        self.key_id = key_id
        try:
            master_key = base64.b64decode(master_key_b64, validate=True)
        except (ValueError, base64.binascii.Error) as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Credential encryption configuration unavailable",
            ) from exc
        if len(master_key) != 32:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Credential encryption configuration unavailable",
            )
        self.master_key = master_key

    def encrypt(self, plaintext: str, aad: bytes) -> tuple[str, str, str]:
        dek = AESGCM.generate_key(bit_length=256)
        data_nonce = os.urandom(12)
        payload_nonce = os.urandom(12)
        ciphertext = AESGCM(dek).encrypt(data_nonce, plaintext.encode("utf-8"), aad)
        dek_aad = b"terranexus-dek-v1:" + self.key_id.encode("utf-8")
        encrypted_dek = AESGCM(self.master_key).encrypt(payload_nonce, dek, dek_aad)

        payload = base64.b64encode(data_nonce + ciphertext).decode("ascii")
        envelope = base64.b64encode(payload_nonce + encrypted_dek).decode("ascii")
        digest = hashlib.sha256(plaintext.encode("utf-8")).hexdigest()
        return payload, envelope, digest

    def decrypt(self, encrypted_payload: str, encrypted_dek: str, aad: bytes) -> str:
        try:
            payload = base64.b64decode(encrypted_payload, validate=True)
            envelope = base64.b64decode(encrypted_dek, validate=True)
            dek_nonce = envelope[:12]
            dek_ciphertext = envelope[12:]
            dek_aad = b"terranexus-dek-v1:" + self.key_id.encode("utf-8")
            dek = AESGCM(self.master_key).decrypt(dek_nonce, dek_ciphertext, dek_aad)

            data_nonce = payload[:12]
            ciphertext = payload[12:]
            plaintext = AESGCM(dek).decrypt(data_nonce, ciphertext, aad)
            return plaintext.decode("utf-8")
        except (ValueError, base64.binascii.Error, InvalidTag) as exc:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Stored credential could not be decrypted",
            ) from exc
