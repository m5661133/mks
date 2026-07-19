# 🧩 أدوات تحدّي «ألغاز بيتكوين» — مجموعة تعليمية

مجموعة أدوات **بلا أي تبعيات خارجية** (بايثون قياسي فقط) لفهم تحدّي ألغاز
بيتكوين والعمل عليه بمنهجية. الفلسفة الحاكمة: **الأصل التقني أثمن من ساعات
GPU العشوائية.** راجع الوثيقة المرجعية:
[`docs/استراتيجية-ألغاز-بيتكوين.md`](docs/استراتيجية-ألغاز-بيتكوين.md).

> ⚠️ تعليمية وبطيئة عمداً من أجل الوضوح — ليست للإنتاج ولا لأي بحث واقعي على
> نطاقات كبيرة (تلك تحتاج GPU وبرامج مثل VanitySearch/BitCrack/Kangaroo).

## التشغيل السريع

```bash
python -m puzzle.cli selftest         # اختبار ذاتي شامل (يتحقّق من ألغاز محلولة)
python -m unittest tests.test_toolkit # 23 اختبار وحدة
```

## أمثلة

```bash
# اشتقاق العنوان من مفتاح خاص (السلسلة الكاملة)
python -m puzzle.cli derive 1 --wif

# معلومات لغز (النطاق، مساحة البحث، جذرها)
python -m puzzle.cli info 71

# تحقّق مستقل من مفتاح مقابل عنوان
python -m puzzle.cli verify 7 --address 19ZewH8Kk1PDbSNdJ97FP4EiCjTRaZMZQA

# بحث خطي في نطاق صغير (المسار الأول: عنوان فقط)
python -m puzzle.cli search --start 1 --end 200000 \
    --address 1BgGZ9tcN4rm9KBzDn7KprQz87SZ26SAMH

# كنغرين بولارد لحل ECDLP في نطاق (المسار الثاني: مفتاح عام معروف)
python -m puzzle.cli kangaroo --a 0x100000 --b 0x1fffff --pubkey <hex>

# حاسبة الجدوى: احتمال/عائد/زمن/تكلفة + قرار EV/Cost
python -m puzzle.cli estimate 71 --gpu "GTX 1080 + GTX 1060" \
    --prize 7.1 --btc-price 100000 --gpu-price 0.20

# قياس معدّل CPU (تعليمي — لتلمس فارق GPU)
python -m puzzle.cli bench
```

> **عتاد GTX 1080 + GTX 1060:** راجع الملحق 9.5 في الوثيقة. باختصار: القوة
> الغاشمة على #71 ≈ 34,000 سنة متوقّعة (EV/Cost ≈ 0.006 = تعليمي فقط). استخدم
> الكرتين للتعلّم والقياس وتدريب كنغرين، لا كرهان مالي. حاوية Claude السحابية
> بلا GPU — شغّل الكرتين على جهازك المحلي بعد `git clone`.

## الوحدات

| الوحدة | الغرض |
|---|---|
| [`puzzle/secp256k1.py`](puzzle/secp256k1.py) | المنحنى الإهليلجي وعملية `k·G` |
| [`puzzle/hash160.py`](puzzle/hash160.py) | SHA-256 / RIPEMD-160 / Base58Check / العنونة |
| [`puzzle/keys.py`](puzzle/keys.py) | الاشتقاق الكامل: مفتاح خاص → عنوان + WIF |
| [`puzzle/linear_search.py`](puzzle/linear_search.py) | المسار الأول: بحث خطي عن HASH160 |
| [`puzzle/kangaroo.py`](puzzle/kangaroo.py) | المسار الثاني: كنغرين بولارد (ECDLP) |
| [`puzzle/verify.py`](puzzle/verify.py) | التحقّق المستقل من أي مفتاح مرشّح |
| [`puzzle/puzzles.py`](puzzle/puzzles.py) | بنية التحدّي، النطاقات، ألغاز محلولة للتحقق |
| [`puzzle/estimate.py`](puzzle/estimate.py) | حاسبة الجدوى: احتمال/عائد/زمن/تكلفة/قرار |
| [`puzzle/bench.py`](puzzle/bench.py) | قياس معدّل CPU (تعليمي) |

## المسندات المُتحقَّق منها

الاختبارات تتحقّق من متجهات معروفة علناً: عنوان لغز #1
(`1BgGZ9tcN4rm9KBzDn7KprQz87SZ26SAMH`)، وقيمة `RIPEMD160("")`، وترميز WIF
للمفتاح `1` — فإذا مرّت الاختبارات فالسلسلة كلها صحيحة ومطابقة لبيتكوين الحقيقي.
