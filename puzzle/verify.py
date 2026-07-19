"""
التحقق المستقل من مفتاح مرشّح — شرط النجاح في الخطة.

القاعدة: أي مفتاح يجده أي بحث يجب أن يُتحقق منه بمسار مستقل (اشتقاق كامل من
جديد ومقارنة العنوان/HASH160). هذا يمنع الأخطاء الصامتة في برامج البحث.
"""

from __future__ import annotations

from . import secp256k1 as ec
from .hash160 import address_to_hash160, hash160
from .keys import derive


def verify_key_for_address(private_key: int, address: str) -> bool:
    """هل ينتج هذا المفتاح الخاص العنوان المعطى (بأي من الصيغتين)؟"""
    idt = derive(private_key)
    return address in (idt.address_compressed, idt.address_uncompressed)


def verify_key_for_hash160(
    private_key: int, target_h160: bytes, *, compressed: bool = True
) -> bool:
    """هل ينتج المفتاح الخاص HASH160 المطلوب بالصيغة المحددة؟"""
    point = ec.public_key_point(private_key)
    pub = ec.encode_public_key(point, compressed=compressed)
    return hash160(pub) == target_h160


def verify_key_for_public_key(private_key: int, public_key: bytes) -> bool:
    """هل k·G يساوي المفتاح العام المعطى؟ (لألغاز المفتاح العام المكشوف)."""
    point = ec.public_key_point(private_key)
    target = ec.decode_public_key(public_key)
    return point == target


def independent_report(private_key: int, address: str | None = None) -> dict:
    """تقرير تحقق كامل قابل للطباعة/الحفظ."""
    idt = derive(private_key)
    report = idt.as_dict()
    if address is not None:
        report["target_address"] = address
        report["matches_target"] = address in (
            idt.address_compressed,
            idt.address_uncompressed,
        )
        try:
            report["target_hash160"] = address_to_hash160(address).hex()
        except Exception as exc:  # noqa: BLE001
            report["target_hash160_error"] = str(exc)
    return report
