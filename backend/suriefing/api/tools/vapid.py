"""웹 푸시용 VAPID 키 쌍 생성: uv run python -m suriefing.api.tools.vapid  → 출력값을 .env에 붙여넣는다."""
import base64

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec


def _b64(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).rstrip(b'=').decode()


def generate() -> tuple[str, str]:
    key = ec.generate_private_key(ec.SECP256R1())
    private = _b64(key.private_numbers().private_value.to_bytes(32, 'big'))
    public = _b64(key.public_key().public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint))
    return public, private


if __name__ == '__main__':
    pub, priv = generate()
    print(f'VAPID_PUBLIC_KEY={pub}\nVAPID_PRIVATE_KEY={priv}')
