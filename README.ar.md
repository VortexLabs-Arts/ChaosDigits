🌐 [English](README.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · **العربية** · [日本語](README.ja.md) · [中文](README.zh.md) · [한국어](README.ko.md) · [Italiano](README.it.md) · [Español](README.es.md) · [हिन्दी](README.hi.md)

<div dir="rtl">

> *قد تحتوي هذه الترجمة على أخطاء: المرجع هو [ملف README الإنجليزي](README.md). التصحيحات مرحّب بها ([CONTRIBUTING.md](CONTRIBUTING.md)).*

# 🎲 ChaosDigits

> **رموز فريدة بنقرة واحدة**: رموز ترويجية، مفاتيح ترخيص، رموز PIN، دعوات، تذاكر، معرّفات…
> **آمن افتراضيًا** (`os.urandom`)، فوري، وكل شيء يبقى على حاسوبك: بدون حساب، بدون خادم، بدون إنترنت.

يحوّل ChaosDigits نمطًا مثل `PROMO-XXXXX` إلى أي عدد تريده من الرموز المختلفة. إنه نافذة (Windows وLinux وmacOS)، وأمر، وصفحة في متصفحك، ومكتبة Python صغيرة. ويعرض **وضع الفوضى** الاختياري والتعليمي عشوائية مستشعرات حاسوبك.

![نافذة ChaosDigits وحوض السمك ASCII](docs/captures/fenetre-en-linux.png)

| الخيارات | رمز QR | وضع الفوضى (تفاصيل) |
|---|---|---|
| ![لوحة الخيارات](docs/captures/options-linux.png) | ![رمز QR](docs/captures/qr-linux.png) | ![وضع الفوضى في لوحة التفاصيل](docs/captures/mode-chaos-linux.png) |

| الفرنسية | اليابانية | `--web` بالعربية |
|---|---|---|
| ![النافذة بالفرنسية](docs/captures/fenetre-fr-linux.png) | ![النافذة باليابانية](docs/captures/fenetre-ja-linux.png) | ![صفحة --web بالعربية](docs/captures/web-ar.png) |

---

## 📦 التثبيت

> **التنزيلات**: أحدث إصدار موجود في تبويب **Releases** مع بصمات SHA-256 لملفاته.

| لديك | افعل هذا |
|---|---|
| Windows | نزّل `ChaosDigits.exe` من تبويب **Releases** وانقر عليه نقرًا مزدوجًا |
| Linux مع سطح مكتب | نزّل `ChaosDigits-linux`، ثم `chmod +x ChaosDigits-linux && ./ChaosDigits-linux` |
| Python 3.8+ (أي نظام) | `pipx install git+https://github.com/VortexLabs-Arts/ChaosDigits` (أو `pip install …`)، ثم `chaosdigits "EKL-XXXX" -n 10` |
| الكود المصدري | `pip install customtkinter`، ثم `python main.py` (النافذة) أو `python -m chaosdigits` (الأمر) |

على Linux، تحتاج النافذة المشغّلة من الكود المصدري أيضًا إلى `sudo apt install python3-tk`. أما المحرك والأمر و`--web` فلا تحتاج إلا إلى Python.

---

## 🚀 3 خطوات

1. **افتح ChaosDigits**: يبدأ بلغة نظامك (10 لغات، زر 🌐، ويُحفظ اختيارك).
2. **اختر نموذجًا**: *أرقام*، *رمز ترويجي*، *مفتاح ترخيص*، *رمز PIN*، *حروف + أرقام*، *سهل التذكر* أو *تذكرة QR*.
3. **انقر على إنشاء**: تظهر الرموز فورًا. انقر على رمز لنسخه، أو استخدم **نسخ الكل** / **حفظ** (نص، CSV لبرنامج Excel، كل رموز QR في ملف .zip).

---

## 🏷️ البادئة والفاصل والطول

ثلاثة حقول تبني النمط لك: **البادئة** `PROMO` + **الفاصل** `-` + **الطول** 5 = `PROMO-XXXXX`. ويُظهر **المثال** الرمادي على الجانب (`PROMO-7K3P9`) شكل الرمز، ولا يُنشأ أبدًا.

في النمط المخصص (**خيارات**) يصبح كل `X` حرفًا عشوائيًا، وكل `#` رقمًا متسلسلًا، ويبقى كل ما عدا ذلك كما هو:

| النمط | مثال |
|---|---|
| `EKL-XXXX` | `EKL-7K3P` |
| `PROMO-XXXX-XXXX` | `PROMO-9QM4-C2HX` |
| `XXXXX-XXXXX-XXXXX` | `4F7TK-9QMC2-HXP6R` |
| `LOT-####-XXXX` | `LOT-0001-7MMV` |

---

## ✨ الميزات

- **7 نماذج** ونمط مخصص، وحروف بدون `0` و`O` و`1` و`I` لتجنّب الالتباس.
- **كلها مختلفة**: رموز الإنشاء الواحد لا تتكرر أبدًا، و**السجل** الاختياري (SQLite محلي) لا يعطي الرمز نفسه مرتين، حتى بعد إعادة التشغيل.
- **تصفية الكلمات المحرجة** (en وfr وes وde وit، ومكتوبة أيضًا بـ `0`/`1`/`3`/`4`/`5`)، مفعّلة افتراضيًا.
- **حرف تحقق** (خوارزمية Damm): يكشف كل خطأ كتابة في حرف واحد وكل تبديل بين حرفين متجاورين؛ و**التحقق من رمز** يجيب ✅ أو ❌.
- **ترقيم** بـ `#` و*البدء من*.
- **رموز سهلة التذكر** مثل `blue-tiger-4821` (كلمات إنجليزية أو فرنسية).
- **رموز QR** بلغة Python خالصة: ملف PNG لكل رمز، أو كلها في ملف .zip.
- **CSV لبرنامج Excel** (الرقم، الرمز، التاريخ والوقت، UTF-8 مع BOM).
- **10 لغات**: الإنجليزية، الفرنسية، الألمانية، العربية (من اليمين إلى اليسار في صفحة الويب)، اليابانية، الصينية، الكورية، الإيطالية، الإسبانية، الهندية.
- **حوض سمك ASCII** خلف البطاقات؛ **تفاصيل ← المؤثرات ← بدون** لنافذة ساكنة (أو `--no-effects`)، وعجلة الفأرة تمرّر القوائم.

---

## 🧩 المكتبة

</div>

```python
from chaosdigits import code, codes, verify, qr_png
codes("EKL-XXXX", 50)   # 50 رمزًا مختلفًا
```

<div dir="rtl">

الخيارات: `alphabet="digits"|"letters"|"alnum"`، `check=True`، `start=1`، `memorable=True`، `words=3`، `registry="codes.db"`، `safe=False`، `lang="ar"`، `mode="chaos"`. الأخطاء هي `ValueError` أو `TypeError` مع رسالة من جملة واحدة.

---

## ⌨️ سطر الأوامر

</div>

```bash
python -m chaosdigits "EKL-XXXX" -n 50
python -m chaosdigits "LOT-####-XXXX" -n 100 --check --csv -o codes.csv
python -m chaosdigits --memorable -n 10
python -m chaosdigits --verify EKL-7K3P-F
python -m chaosdigits "TICKET-XXXXX" -n 20 --qr qr
```

<div dir="rtl">

رمز واحد في كل سطر، ولا شيء غيره. خيارات أخرى: `--json`، `--alphabet digits|letters|alnum`، `--start N`، `--no-filter`، `--registry [FILE]`، `--words 2|3`، `--lang ar`، `--chaos`، `--help`. رمز الخروج `0` عند النجاح، و`1` عند الخطأ. عند التثبيت بـ pip/pipx يصبح اسم الأمر ببساطة `chaosdigits`.

---

## 🌐 وضع الويب

يفتح `python -m chaosdigits --web` الواجهة نفسها في متصفحك، يقدّمها حاسوبك أنت على `127.0.0.1` فقط (أوقفه بـ Ctrl+C): النماذج، الخيارات، رموز QR، CSV، ‏.zip، و10 لغات. كل شيء داخل الحزمة: بدون CDN، بدون ملف خارجي.

يُرفض أي `--host` آخر. لفتحه لشبكتك عن قصد: `--host 0.0.0.0 --allow-remote`. عندها يُطلب رمز سري عشوائي في العنوان، ويظهر تحذير، ويُعطَّل وضع الفوضى للزوار عن بُعد.

---

## 🌀 وضع الفوضى

فعّل **وضع الفوضى** في **تفاصيل** (في النافذة أو صفحة الويب)، أو استخدم `--chaos` أو `mode="chaos"`. عندها يقرأ ChaosDigits مستشعرات حاسوبك (الفأرة، الساعات، تذبذب المعالج، الشبكة، الأقراص…: 33 مصدرًا على Windows، و24 على Linux، و7 على macOS)، ويحوّل كل قياس إلى ASCII، ويخلطه في طاحونة من 27 صيغة رياضية، ويعرض المصادر مع حالتها OK / فشل. ويعرض `python -m chaosdigits --diagnostic` الشيء نفسه في الطرفية.

**وضع الفوضى تعليمي: يُظهر عشوائية حاسوبك، لكن الأمان يأتي من `os.urandom`.** تُخلط نتيجة المستشعرات والطاحونة دائمًا مع `os.urandom(32)` في BLAKE2b، ثم تُسحب الحروف بواسطة HMAC-DRBG (SHA-256) مُهيّأ بهذا الخليط ويُجدَّد بـ `os.urandom` في كل إنشاء. وبدون وضع الفوضى لا يُقرأ أي مستشعر على الإطلاق.

---

## 🤖 الاستخدام مع الذكاء الاصطناعي

لا واجهة تحتاج إلى تخمين: نمط، وعدد، ودالة واحدة أو أمر واحد. يشرح [`AGENTS.md`](AGENTS.md) كل شيء في بضعة أسطر. قل لمساعدك: «استخدم `codes("MY-PREFIX-XXXX", n)` من chaosdigits».

---

## 🔒 الأمان

- كل رمز يأتي من `os.urandom` (وحدة `secrets`)، ويُسحب **بدون انحياز** (أخذ العينات بالرفض).
- لا شيء يغادر حاسوبك. وضع الويب يستمع على `127.0.0.1` فقط، إلا إذا أضفت `--allow-remote` (وعندها مع رمز سري).
- وضع الفوضى لا يقرأ أبدًا الحافظة ولا عناوين النوافذ ولا المفاتيح المكتوبة.
- ChaosDigits مخصص للرموز، **وليس لكلمات المرور أو مفاتيح التشفير**: استخدم مدير كلمات مرور (Bitwarden، KeePass…) أو وحدة `secrets`.

---

## 📄 الترخيص والشكر

ترخيص MIT: افعل به ما تشاء. من إنتاج VortexLabs Arts. حوض السمك ASCII ومُرمِّز QR وكاتب PNG وقوائم الكلمات كُتبت خصيصًا لـ ChaosDigits: بدون أي كود من طرف ثالث. الترجمات والمساهمات: [CONTRIBUTING.md](CONTRIBUTING.md). الاختبارات: `python tests/test_v5.py` (و`test_moulin.py` و`test_v3.py` و`test_v4.py`)؛ البناء: `build.bat` ‏(Windows) أو `./build.sh` ‏(Linux).

</div>
