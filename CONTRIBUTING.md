# Contributing

**[English](#english) · [العربية](#arabic)**

<a id="english"></a>

Thank you for helping make speech technology work better for Iraqi Arabic. You can contribute in four ways.

## 1. Recordings

Recordings are the most valuable contribution, and they carry people's voices, so these rules are required:

- **Consent first.** Every speaker must agree, in writing (a message is enough), that their voice may be used in this benchmark and published under the project's terms. Keep that record yourself; do not put it in the repository.
- **Only read sentences.** Speakers read the sentences from a manifest. Never upload real customer calls, voicemails or any recording of someone who did not agree.
- **No personal data.** Do not say real names, phone numbers, addresses, ID numbers or medical details in a recording. If a speaker changes a word, write what was actually said in the `reference` column.
- **Anonymous speaker IDs.** Use IDs like `speaker5`, never names. You may add optional details in a separate column (for example `gender`, `age_range`, `region` such as Baghdad, Basra, Mosul) only if the speaker agreed.
- **Format.** One sentence per file, under 60 seconds. Phone recordings (m4a, ogg, wav) are fine; the script converts them. Note in your pull request whether they were recorded directly or over a call.
- **Where to put them.** Audio files are ignored by git by default. Open an issue first to agree where large audio files will be hosted (for example a dataset hub or a release asset).

## 2. Sentence sets (manifests)

- Create `manifest_<domain>.csv` in UTF-8 with the header `file,reference,speaker`.
- Write natural Iraqi sentences that a caller would really say for that domain, about 30 per file.
- Spell words as Iraqis usually write them; the script already treats گ/ك, چ/ج, ة/ه and similar pairs as equal.
- No real names of people, shops or clinics, no phone numbers, no prices tied to a real business.

## 3. Providers

- Follow "How to add a provider" in the README.
- Read every key from environment variables and add them to `.env.example` with empty values.
- **Never commit a key, token or `.env` file.** If you commit one by mistake, revoke it with the provider at once; deleting the commit is not enough.
- Test with at least a few recordings and include the `summary.json` you got in the pull request.

## 4. Results and fixes

- Report results with `results/RESULTS_TEMPLATE.md`, and say which recordings, model names and date you used.
- Bug fixes and improvements to normalisation are welcome. Explain the Iraqi spelling case your change handles.

## Pull requests

Keep each pull request to one kind of change, describe what you tested, and be kind in reviews. By contributing you agree that your contribution is released under the project's [MIT License](LICENSE).

---

<div dir="rtl">

<a id="arabic"></a>

# المساهمة بالمشروع

شكراً لأنك تساعد حتى تشتغل تقنيات الكلام أحسن مع اللهجة العراقية. تكدر تساهم بأربع طرق.

## 1. التسجيلات

التسجيلات أهم مساهمة، وبيها أصوات ناس، فهذي الشروط لازمة:

- **الموافقة أولاً.** كل متكلم لازم يوافق كتابياً (رسالة تكفي) إن صوته يُستخدم بهذا المقياس ويُنشر حسب شروط المشروع. احتفظ بالموافقة عندك، لا تحطها بالريبو.
- **بس قراءة الجمل.** المتكلم يقرا الجمل من ملف الجمل. لا ترفع أبداً مكالمات زبائن حقيقية أو رسائل صوتية أو أي تسجيل لشخص ما وافق.
- **بدون بيانات شخصية.** لا ينقال بالتسجيل اسم حقيقي، رقم تلفون، عنوان، رقم هوية، أو تفاصيل صحية. إذا المتكلم بدّل كلمة، اكتب اللي انقال فعلاً بعمود `reference`.
- **رموز بدل الأسماء.** استخدم رموز مثل `speaker5`، مو أسماء. تكدر تضيف تفاصيل اختيارية بعمود منفصل (مثل الجنس، الفئة العمرية، المحافظة: بغداد، البصرة، الموصل) بس إذا المتكلم وافق.
- **الصيغة.** جملة وحدة بكل ملف، أقل من 60 ثانية. تسجيلات الموبايل (m4a وogg وwav) تمشي والسكربت يحولها. اكتب بالطلب إذا التسجيل مباشر لو عبر مكالمة.
- **وين تنحط.** ملفات الصوت ما تنرفع للريبو افتراضياً. افتح issue أولاً حتى نتفق وين تنرفع الملفات الكبيرة.

## 2. ملفات الجمل

- سوّي ملف `manifest_<القطاع>.csv` بترميز UTF-8 بالعناوين `file,reference,speaker`.
- اكتب جمل عراقية طبيعية يكولها المتصل فعلاً بهذا القطاع، حوالي 30 جملة بالملف.
- اكتب الكلمات مثل ما العراقيين يكتبوها عادة، والسكربت أصلاً يعتبر گ/ك وچ/ج وة/ه وأمثالها نفس الشي.
- بدون أسماء حقيقية لأشخاص أو محلات أو عيادات، وبدون أرقام تلفونات أو أسعار مربوطة بمحل حقيقي.

## 3. الخدمات

- اتبع قسم إضافة خدمة جديدة بالـ README.
- اقرأ كل مفتاح من متغيرات البيئة وضيفه لـ `.env.example` بقيمة فارغة.
- **لا ترفع أبداً مفتاح أو توكن أو ملف `.env`.** إذا رفعت واحد بالغلط، ألغيه من الخدمة فوراً، لأن حذف الـ commit ما يكفي.
- جرّب على كم تسجيل على الأقل، وحط ملف `summary.json` اللي طلعلك بالطلب.

## 4. النتائج والتصليحات

- انشر النتائج بقالب `results/RESULTS_TEMPLATE.md`، واكتب أي تسجيلات وأسماء نماذج وتاريخ استخدمت.
- نرحب بتصليح الأخطاء وتحسين توحيد الإملاء. اشرح حالة الكتابة العراقية اللي يعالجها تعديلك.

## طلبات الدمج

خلي كل طلب لنوع واحد من التغيير، اكتب شنو جربت، وكون لطيف بالمراجعات. بمساهمتك توافق إن مساهمتك تنشر تحت [رخصة MIT](LICENSE) مال المشروع.

</div>
