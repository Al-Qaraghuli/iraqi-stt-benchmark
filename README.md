# Iraqi Arabic Speech-to-Text Benchmark

**[English](#english) · [العربية](#arabic)**

<a id="english"></a>

An open, reproducible benchmark that measures how well speech-to-text (STT) services understand **Iraqi Arabic dialect** in everyday customer-service conversations: booking a clinic appointment, ordering from a restaurant, or buying from a local market.

> **Status:** early release. The script and sentence sets are ready and were tested with mock providers. **They have not yet been run on real recordings**, so there are no published results yet. See [Roadmap](#roadmap).

## Why this matters

Tens of millions of people speak Iraqi Arabic, and more businesses in Iraq want voice assistants that answer phone and WhatsApp calls. Yet most speech-to-text systems are trained and evaluated mainly on Modern Standard Arabic or on a few well-resourced dialects.

Existing research benchmarks cover Arabic dialects broadly, for example *Arab Voices*, *Almieyar* and a benchmark for the Arabic call domain. What we could not find is a small, open, practical benchmark that:

- focuses on **Iraqi dialect** as people actually speak it on the phone,
- uses **real business tasks** (clinics, restaurants, markets) with everyday Iraqi words such as شكد، باجر، اكو، شنو،
- compares **commercial APIs side by side** on the same recordings with the same scoring, and
- lets anyone **add their own recordings and providers** in a few minutes.

Developers and small companies in Iraq need this to choose a provider with evidence instead of guessing, and providers can use it to see where Iraqi speech still fails.

## What it measures

For each provider, and for each domain file you run:

| Metric | Meaning |
| --- | --- |
| `mean_wer` | Word error rate. Lower is better. |
| `mean_cer` | Character error rate. Lower is better. |
| `understood_share` | Share of recordings with WER of 15% or less. |
| `median_seconds` | Median time from sending the audio to getting the text. |
| `failed` | Number of recordings where the provider returned an error. |

Before scoring, text is normalised so that spelling differences that do not change meaning are not counted as errors: diacritics, tatweel, punctuation, أ/إ/آ → ا, ة → ه, ى → ي, گ → ك, چ → ج, and Arabic-Indic digits.

## Sentence sets

| File | Domain | Sentences |
| --- | --- | --- |
| `manifest_clinic.csv` | Clinics: bookings, appointments, fees | 30 |
| `manifest_restaurant.csv` | Restaurants: orders, delivery, table booking | 30 |
| `manifest_market.csv` | Markets: items, prices, credit | 30 |

Each manifest is a UTF-8 CSV with the columns `file,reference,speaker`. `reference` is exactly what the speaker said. All sentences are invented. A few deliberately include a made-up name, a made-up phone number read out as words, and well-known public places in Baghdad, to test how services handle names, numbers and addresses.

Suggested recording plan: 4 speakers (men and women, different ages) read each set, giving 120 recordings per domain. Record on a phone, as a caller would, and record part of them over a WhatsApp call, since call audio is lower quality.

## Providers

| Provider | Environment variables | Default model / locale |
| --- | --- | --- |
| OpenAI | `OPENAI_API_KEY` | `gpt-transcribe` (`OPENAI_STT_MODEL`) |
| Azure Speech | `AZURE_SPEECH_KEY`, `AZURE_SPEECH_REGION` | locale `ar-IQ` (`AZURE_STT_LOCALE`) |
| ElevenLabs | `ELEVENLABS_API_KEY` | `scribe_v2` (`ELEVENLABS_STT_MODEL`) |
| Local Whisper (open model) | `LOCAL_WHISPER_MODEL` | a model name or a fine-tuned model folder; needs `training/requirements-train.txt` |

A provider runs only when its keys are set, so you can start with one. Model names change over time; set the variable to the current model name from the provider's documentation.

## How to run

1. Install Python 3.10+ and ffmpeg (used to convert phone audio such as m4a and ogg to 16 kHz mono WAV).
2. Install the dependency:
   ```bash
   python3 -m pip install -r requirements.txt
   ```
3. Put your recordings in a folder, for example `recordings/`, with file names matching the `file` column of the manifest.
4. Copy `.env.example` to `.env`, fill in the keys you have, and load it:
   ```bash
   cp .env.example .env
   set -a; source .env; set +a
   ```
   On Windows, use `set NAME=value` in Command Prompt or `$env:NAME="value"` in PowerShell.
5. Run one domain at a time:
   ```bash
   python3 stt_benchmark.py --manifest manifest_clinic.csv --audio-dir recordings --out results_clinic
   python3 stt_benchmark.py --manifest manifest_restaurant.csv --audio-dir recordings --out results_restaurant
   python3 stt_benchmark.py --manifest manifest_market.csv --audio-dir recordings --out results_market
   ```
   Add `--only openai azure` to run selected providers.

Each output folder contains `summary.json` (one row per provider) and `results_detail.csv` (every recording and provider, with the reference and the transcript). Copy the numbers into [`results/RESULTS_TEMPLATE.md`](results/RESULTS_TEMPLATE.md) to report them.

Notes:

- The Azure short-audio endpoint used here accepts up to 60 seconds per file, so keep one sentence per recording.
- If OpenAI rejects the language field, run with `OPENAI_STT_LANGUAGES=""` to let the model detect the language.
- Providers charge per minute of audio. A few hundred short clips cost little, but check your account's prices first.

## How to add a provider

1. In `stt_benchmark.py`, write a function that takes a WAV path (16 kHz, mono) and returns the transcript. Read keys from environment variables, never from the code.
   ```python
   def myprovider_transcribe(wav: Path) -> str:
       with wav.open("rb") as f:
           resp = requests.post(
               "https://api.example.com/v1/transcribe",
               headers={"Authorization": f"Bearer {os.environ['MYPROVIDER_API_KEY']}"},
               files={"file": (wav.name, f, "audio/wav")},
               data={"language": "ar"},
               timeout=TIMEOUT_SECONDS,
           )
       resp.raise_for_status()
       return resp.json().get("text", "")
   ```
2. Add it to the `PROVIDERS` list with the variables it needs:
   ```python
   Provider("myprovider", ("MYPROVIDER_API_KEY",), myprovider_transcribe),
   ```
3. Add the variables to `.env.example` and a row to the providers table above.

Open-source models (for example a local Whisper model) can be added the same way: the function runs the model and returns the text.

## Training an open Iraqi model

The [`training/`](training/README.md) folder prepares openly licensed Iraqi speech and fine-tunes an open Whisper model, which can then be scored here with the `local_whisper` provider. [DATA_SOURCES.md](DATA_SOURCES.md) lists which datasets are allowed and why. We found only about 13 hours of clearly licensed, labelled Iraqi speech so far, so consented recordings matter most.

## Roadmap

- [x] Scoring with Arabic normalisation suited to Iraqi spelling
- [x] Three commercial providers, a local open-model provider and three domain sentence sets
- [x] Data preparation and Whisper fine-tuning scripts (tested on synthetic audio only)
- [ ] Collect the first set of consented recordings
- [ ] Publish the first results per provider and domain
- [ ] Fine-tune and publish a first open Iraqi Whisper model
- [ ] Add more domains (government services, banking, transport) and speakers from more regions of Iraq

## Contributing

Recordings, new sentence sets, new providers and fixes are welcome. Please read [CONTRIBUTING.md](CONTRIBUTING.md) first, especially the rules on speaker consent and personal data.

## License

[MIT](LICENSE) © 2026 Mohammed Hameed Khudhair Al-Qaraghuli

---

<div dir="rtl">

<a id="arabic"></a>

# مقياس تحويل الكلام إلى نص للهجة العراقية

مقياس مفتوح وقابل للإعادة، يقيس شكد خدمات تحويل الكلام إلى نص تفهم **اللهجة العراقية** بمحادثات خدمة الزبائن اليومية: حجز موعد بعيادة، طلب من مطعم، أو شراء من ماركت.

> **الحالة:** إصدار أولي. السكربت وملفات الجمل جاهزة وتمت تجربتها بخدمات وهمية، **بس بعد ما انشغلت على تسجيلات حقيقية**، فما اكو نتائج منشورة لحد الآن.

## ليش هذا المشروع مهم

عشرات الملايين يحچون عراقي، وشركات هواية بالعراق تريد مساعد صوتي يرد على التلفون ومكالمات الواتساب. بس أغلب خدمات تحويل الكلام لنص تتدرب وتنقاس على الفصحى أو على لهجات قليلة عدها بيانات وفيرة.

اكو مقاييس بحثية تغطي اللهجات العربية بشكل عام، مثل *Arab Voices* و*Almieyar* ومقياس لمكالمات الكول سنتر العربية. اللي ما لكيناه هو مقياس صغير ومفتوح وعملي:

- يركز على **اللهجة العراقية** مثل ما الناس يحچون بالتلفون،
- يستخدم **مهام شغل حقيقية** (عيادات، مطاعم، ماركت) بكلمات عراقية يومية مثل شكد، باجر، اكو، شنو،
- يقارن **الخدمات التجارية جنب بعض** بنفس التسجيلات ونفس طريقة الحساب،
- ويخلي أي واحد **يضيف تسجيلاته وخدماته** بدقايق.

المطورين والشركات الصغيرة بالعراق يحتاجونه حتى يختارون الخدمة بدليل مو بالتخمين، والشركات المزودة تكدر تستخدمه حتى تشوف وين الكلام العراقي بعده يفشل.

## شنو يقيس

لكل خدمة، ولكل ملف قطاع تشغله:

| المقياس | المعنى |
| --- | --- |
| `mean_wer` | نسبة الكلمات الغلط. كل ما تنزل أحسن. |
| `mean_cer` | نسبة الحروف الغلط. كل ما تنزل أحسن. |
| `understood_share` | نسبة التسجيلات اللي غلطها 15% أو أقل. |
| `median_seconds` | الوقت الوسطي من إرسال الصوت لحد ما يرجع النص. |
| `failed` | عدد التسجيلات اللي رجعت بيها الخدمة خطأ. |

قبل الحساب، السكربت يوحّد الإملاء حتى ما ينحسب اختلاف الكتابة غلط: التشكيل، التطويل، الترقيم، أ/إ/آ ← ا، ة ← ه، ى ← ي، گ ← ك، چ ← ج، والأرقام العربية.

## ملفات الجمل

| الملف | القطاع | عدد الجمل |
| --- | --- | --- |
| `manifest_clinic.csv` | عيادات: حجز ومواعيد وكشفية | 30 |
| `manifest_restaurant.csv` | مطاعم: طلبات وتوصيل وحجز ميز | 30 |
| `manifest_market.csv` | ماركت: غراض وأسعار ودين | 30 |

كل ملف CSV بترميز UTF-8 بيه الأعمدة `file,reference,speaker`. عمود `reference` هو اللي انقال بالضبط. كل الجمل مألفة. قسم منها بيه عن قصد اسم وهمي، ورقم تلفون وهمي ينقرا بالكلمات، وأماكن عامة معروفة ببغداد، حتى نختبر شلون الخدمات تتعامل ويه الأسماء والأرقام والعناوين.

خطة التسجيل المقترحة: 4 أشخاص (رجال ونساء، أعمار مختلفة) كل واحد يقرا الجمل، فيصير 120 تسجيل لكل قطاع. سجّل بالموبايل مثل ما الزبون يتصل، وسجّل قسم منها بمكالمة واتساب لأن جودتها أقل.

## الخدمات

| الخدمة | المتغيرات | النموذج أو اللهجة الافتراضية |
| --- | --- | --- |
| OpenAI | `OPENAI_API_KEY` | `gpt-transcribe` (`OPENAI_STT_MODEL`) |
| Azure Speech | `AZURE_SPEECH_KEY` و`AZURE_SPEECH_REGION` | لهجة `ar-IQ` (`AZURE_STT_LOCALE`) |
| ElevenLabs | `ELEVENLABS_API_KEY` | `scribe_v2` (`ELEVENLABS_STT_MODEL`) |
| Whisper محلي (نموذج مفتوح) | `LOCAL_WHISPER_MODEL` | اسم نموذج أو فولدر نموذج متدرب، ويحتاج `training/requirements-train.txt` |

أي خدمة ما حاطط مفاتيحها ما تشتغل، فتكدر تبدي بوحدة. أسماء النماذج تتغير، فحط اسم النموذج الحالي من توثيق الخدمة.

## طريقة التشغيل

1. نصّب Python 3.10 أو أحدث وffmpeg (لتحويل صوت الموبايل مثل m4a وogg).
2. نصّب المكتبة: `python3 -m pip install -r requirements.txt`
3. حط التسجيلات بفولدر مثل `recordings/`، وخلي أسماء الملفات نفس عمود `file`.
4. انسخ `.env.example` باسم `.env`، املأ المفاتيح اللي عندك، وحمّلها بـ `set -a; source .env; set +a`. على ويندوز استخدم `set NAME=value` بالـ Command Prompt أو `$env:NAME="value"` بالـ PowerShell.
5. شغّل كل قطاع لوحده، مثلاً:
   `python3 stt_benchmark.py --manifest manifest_clinic.csv --audio-dir recordings --out results_clinic`
   وتكدر تضيف `--only openai azure` حتى تشغّل خدمات معينة.

بكل فولدر نتائج اكو `summary.json` (سطر لكل خدمة) و`results_detail.csv` (كل تسجيل بكل خدمة مع النص الأصلي والنص اللي طلع). انقل الأرقام إلى `results/RESULTS_TEMPLATE.md` حتى تنشرها.

ملاحظات: Azure بهذي الطريقة يقبل لحد 60 ثانية بالتسجيل، فخلي كل جملة تسجيل منفصل. إذا OpenAI رجّع خطأ على حقل اللغة، شغّل بـ `OPENAI_STT_LANGUAGES=""`. الخدمات تحاسب على دقيقة الصوت، فتأكد من الأسعار بحسابك.

## إضافة خدمة جديدة

1. بملف `stt_benchmark.py` اكتب دالة تاخذ مسار ملف WAV وترجّع النص. اقرأ المفاتيح من متغيرات البيئة، لا تكتبها بالكود.
2. ضيفها لقائمة `PROVIDERS` مع المتغيرات اللي تحتاجها.
3. ضيف المتغيرات لـ `.env.example` وسطر بجدول الخدمات.

المثال الكامل موجود بالقسم الإنكليزي فوق. النماذج المفتوحة (مثل Whisper محلي) تنضاف بنفس الطريقة.

## تدريب نموذج عراقي مفتوح

فولدر `training/` يجهز كلام عراقي برخص مفتوحة ويدرب نموذج Whisper مفتوح، وبعدين ينقاس هنا بخدمة `local_whisper`. ملف DATA_SOURCES.md يوضح أي مجموعات بيانات مسموحة وليش. لحد الآن لكينا بس حوالي 13 ساعة كلام عراقي مرخص بوضوح، فالتسجيلات بموافقة أصحابها هي الأهم.

## المساهمة

نرحب بالتسجيلات، وملفات جمل جديدة، وخدمات جديدة، والتصليحات. اقرأ [CONTRIBUTING.md](CONTRIBUTING.md) أولاً، خصوصاً شروط موافقة المتكلم والبيانات الشخصية.

## الرخصة

[MIT](LICENSE) © 2026 Mohammed Hameed Khudhair Al-Qaraghuli

</div>
