"""
الطبقة عالية المستوى: من المفتاح الخاص إلى العنوان، خطوة بخطوة.

هذه هي السلسلة التي يجب أن يفهمها كل من يعمل على الألغاز:

    k (256-bit)  →  P = k·G  →  ترميز المفتاح العام  →  HASH160  →  عنوان
"""

from __future__ import annotations

from dataclasses import dataclass

from . import secp256k1 as ec
from .hash160 import hash160, hash160_to_address


@dataclass(frozen=True)
class Identity:
    """كل المشتقات لمفتاح خاص واحد، بالصيغتين المضغوطة وغير المضغوطة."""

    private_key: int
    public_key_compressed: bytes
    public_key_uncompressed: bytes
    hash160_compressed: bytes
    hash160_uncompressed: bytes
    address_compressed: str
    address_uncompressed: str

    def as_dict(self) -> dict:
        return {
            "private_key_hex": f"{self.private_key:064x}",
            "private_key_int": self.private_key,
            "public_key_compressed": self.public_key_compressed.hex(),
            "public_key_uncompressed": self.public_key_uncompressed.hex(),
            "hash160_compressed": self.hash160_compressed.hex(),
            "hash160_uncompressed": self.hash160_uncompressed.hex(),
            "address_compressed": self.address_compressed,
            "address_uncompressed": self.address_uncompressed,
        }


def derive(private_key: int) -> Identity:
    """اشتق كل شيء من مفتاح خاص عددي."""
    point = ec.public_key_point(private_key)
    pk_c = ec.encode_public_key(point, compressed=True)
    pk_u = ec.encode_public_key(point, compressed=False)
    h_c = hash160(pk_c)
    h_u = hash160(pk_u)
    return Identity(
        private_key=private_key,
        public_key_compressed=pk_c,
        public_key_uncompressed=pk_u,
        hash160_compressed=h_c,
        hash160_uncompressed=h_u,
        address_compressed=hash160_to_address(h_c),
        address_uncompressed=hash160_to_address(h_u),
    )


def private_key_to_wif(private_key: int, compressed: bool = True) -> str:
    """
    ترميز WIF للمفتاح الخاص (Wallet Import Format) لاستيراده في محفظة.
    version 0x80 للشبكة الرئيسية؛ لاحقة 0x01 للمفاتيح المضغوطة.
    """
    from .hash160 import base58check_encode

    payload = private_key.to_bytes(32, "big")
    if compressed:
        payload += b"\x01"
    return base58check_encode(payload, version=0x80)
