# Data sources for training

**[English](#english) · [العربية](#arabic)**

<a id="english"></a>

This project trains only on speech whose license clearly allows training and sharing the result. Audio that is merely public (YouTube, TikTok, Facebook, TV or radio) is **not** free to use, and we do not collect it ourselves.

`training/prepare_data.py` enforces this: it only accepts sources marked `CC0-1.0`, `CC-BY-4.0`, `CC-BY-SA-4.0` or `own-consented`, and writes an `ATTRIBUTION.md` next to the prepared data.

Last checked: 29 December 2026. Licenses can change, so check each source's own page again before you download.

## Usable

| Source | Iraqi audio | License | Notes |
| --- | --- | --- | --- |
| Our own consented recordings | grows with contributions | `own-consented`, released as CC BY 4.0 | Read speech with written consent from each speaker. See CONTRIBUTING.md. |
| **MASC: Massive Arabic Speech Corpus** (IEEE DataPort) | About **13 hours** labelled Iraqi, as counted in the 2025 paper "Overcoming Data Scarcity in Multi-Dialectal Arabic ASR via Whisper Fine-Tuning". Total corpus: 1,000 hours. | **CC BY 4.0** on IEEE DataPort, the publisher's page | The audio was collected from about 700 YouTube channels. Metadata has `country` and `dialect` fields used to select Iraqi speech. A Hugging Face mirror (`abdusah/masc`) labels it CC BY-NC 4.0, which conflicts with the publisher; we follow the publisher's CC BY 4.0. Because the audio came from YouTube, we **do not redistribute MASC audio**; users download it from IEEE DataPort themselves. |
| **Iraqi Dialect TTS Corpus** (GitHub, Hayder Kharrufa) | Size not stated on the page | **CC BY 4.0** (README) | Custom-recorded Iraqi audio with text, made for text-to-speech, so likely few speakers. Data is hosted on Google Drive. Check the LICENSE file and clip count before use. |
| **Mozilla Common Voice, Arabic** | No curated dialect labels; mostly read Modern Standard Arabic | **CC0 1.0** | Useful to keep general Arabic ability. Iraqi speakers can be picked only where contributors filled the free-text accent field. Now distributed through the Mozilla Data Collective. |

## Not usable for an open, commercially usable model

| Source | Why |
| --- | --- |
| SADA (Saudi Audio Dataset for Arabic) | CC BY-NC-SA 4.0 (non-commercial). Mainly Saudi dialects. |
| GigaSpeech 3 (Arabic, includes Iraqi) | License or terms of use not found on the pages we checked. Weakly labelled web audio. Recheck when its dataset card is available. |
| Iraqi Arabic Conversational Telephone Speech (LDC2006S45) | Linguistic Data Consortium catalogue; paid LDC licence. Catalogue page was down when checked. |
| ARCADE (Arabic radio dialect corpus) | No transcripts (dialect labels only). The paper describes it as for academic and research use. |
| factlogic/iraqi-arabic-dialect-corpus, ArSyra Iraqi | Text only, no audio, and non-commercial licenses. |
| Any YouTube, TikTok, Facebook, TV or radio audio we collect ourselves | Public is not the same as licensed. Platform terms and the speakers' rights apply. |

## What this means

With clear licenses, there are only about **13 hours** of labelled Iraqi speech available today, plus a small TTS corpus. That is enough to adapt a pre-trained Whisper model a little, not to train one from scratch. The fastest way to grow is consented recordings from Iraqi speakers, which is why CONTRIBUTING.md asks for them.

---

<div dir="rtl">

<a id="arabic"></a>

# مصادر بيانات التدريب

المشروع يتدرب بس على كلام رخصته تسمح بوضوح بالتدريب ونشر النتيجة. الصوت المنشور بس (يوتيوب، تيك توك، فيسبوك، تلفزيون، راديو) **مو** معناه مسموح استخدامه، وإحنا ما نجمعه.

سكربت `training/prepare_data.py` يفرض هذا: يقبل بس المصادر اللي رخصتها `CC0-1.0` أو `CC-BY-4.0` أو `CC-BY-SA-4.0` أو `own-consented` (تسجيلاتنا بموافقة)، ويكتب ملف `ATTRIBUTION.md` بالإسناد.

آخر فحص: 29 كانون الأول 2026. الرخص تتغير، فراجع صفحة كل مصدر قبل التنزيل.

## المصادر المسموحة

| المصدر | الصوت العراقي | الرخصة | ملاحظات |
| --- | --- | --- | --- |
| تسجيلاتنا بموافقة المتكلمين | يكبر ويا المساهمات | تنشر بـ CC BY 4.0 | قراءة جمل بموافقة كتابية من كل متكلم. |
| **MASC** على IEEE DataPort | حوالي **13 ساعة** عراقي حسب بحث 2025 عن تدريب Whisper على اللهجات. الكلي 1000 ساعة. | **CC BY 4.0** حسب صفحة الناشر | الصوت مجموع من حوالي 700 قناة يوتيوب. نسخة Hugging Face مكتوب عليها CC BY-NC 4.0 وهذا يتعارض ويا الناشر، فنمشي على صفحة الناشر. لأن الأصل يوتيوب، **ما نعيد نشر صوت MASC**، وكل واحد ينزله بنفسه من الناشر. |
| **Iraqi Dialect TTS Corpus** على GitHub | الحجم مو مذكور | **CC BY 4.0** | تسجيلات عراقية مسوية لتحويل النص لكلام، فغالباً متكلمين قليلين. تأكد من ملف الرخصة وعدد المقاطع قبل الاستخدام. |
| **Common Voice العربي** من Mozilla | ما بيه تصنيف لهجات، أغلبه فصحى مقروءة | **CC0 1.0** | مفيد حتى يحافظ النموذج على العربي العام. |

## مصادر ما تنفع لنموذج مفتوح يستخدم تجارياً

- **SADA:** رخصة غير تجارية، وأغلبه سعودي.
- **GigaSpeech 3:** بيه عراقي بس ما لكينا رخصته.
- **مكالمات LDC العراقية:** رخصة مدفوعة.
- **ARCADE:** بدون نصوص، وللبحث الأكاديمي.
- **مجموعات نصية عراقية** (factlogic وArSyra): نص بدون صوت ورخص غير تجارية.
- **أي صوت نجمعه من يوتيوب أو مواقع التواصل أو التلفزيون:** المنشور مو معناه مرخص.

## الخلاصة

بالرخص الواضحة، المتوفر اليوم حوالي **13 ساعة** كلام عراقي مع نصوصه، ومجموعة صغيرة ثانية. هذا يكفي لتكييف نموذج Whisper جاهز شوية، مو لتدريب نموذج من الصفر. أسرع طريق للتوسع هو تسجيلات عراقية بموافقة أصحابها.

</div>
