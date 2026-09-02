import { payments, networks } from "bitcoinjs-lib";

/**
 * اشتقاق عنوان خزنة قسط: P2WSH لتعدّد توقيع 2-من-3
 * (المشتري · البائع · قسط) بترتيب BIP-67 القاموسي،
 * فلا يتأثّر العنوان بترتيب تمرير الأطراف.
 *
 * يجب أن يطابق الاشتقاق نواة Rust حرفياً (`qist-btc/src/escrow.rs`) —
 * الحارس بينهما: `test/vault-parity.test.ts`.
 */

/** يقبل المفتاح مع بادئة 0x أو بدونها ويعيده بايتات بعد التحقق. */
function parsePubkey(hex: string): Uint8Array {
  const clean = hex.startsWith("0x") || hex.startsWith("0X") ? hex.slice(2) : hex;
  if (clean.length !== 66 || !/^[0-9a-fA-F]+$/.test(clean)) {
    throw new Error(`مفتاح عام غير صالح: يجب أن يكون 66 حرف hex (مضغوط) — ورد ${clean.length}`);
  }
  const prefix = clean.slice(0, 2);
  if (prefix !== "02" && prefix !== "03") {
    throw new Error(`مفتاح عام غير مضغوط: البادئة يجب أن تكون 02 أو 03 — وردت ${prefix}`);
  }
  return Uint8Array.from(Buffer.from(clean, "hex"));
}

/** مقارنة بايتات قاموسية (BIP-67). */
function compareBytes(a: Uint8Array, b: Uint8Array): number {
  for (let i = 0; i < Math.min(a.length, b.length); i++) {
    if (a[i] !== b[i]) return a[i] - b[i];
  }
  return a.length - b.length;
}

/**
 * عنوان الخزنة على Bitcoin mainnet (bech32 يبدأ بـ bc1q، طوله 62).
 * @param buyerPubkey  المفتاح المضغوط للمشتري (hex، مع 0x أو بدونه)
 * @param sellerPubkey المفتاح المضغوط للبائع
 * @param qistPubkey   المفتاح المضغوط لقسط (المنسّق)
 */
export function vaultAddress(
  buyerPubkey: string,
  sellerPubkey: string,
  qistPubkey: string
): string {
  const pubkeys = [buyerPubkey, sellerPubkey, qistPubkey]
    .map(parsePubkey)
    .sort(compareBytes);

  const { address } = payments.p2wsh({
    redeem: payments.p2ms({ m: 2, pubkeys, network: networks.bitcoin }),
    network: networks.bitcoin,
  });
  if (!address) throw new Error("تعذّر اشتقاق عنوان الخزنة");
  return address;
}
