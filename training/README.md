# Fine-tuning an open model for Iraqi Arabic

**[English](#english) · [العربية](#arabic)**

<a id="english"></a>

Goal: adapt an open Whisper model to Iraqi dialect using only openly licensed and consented speech, then score it on the same benchmark as the commercial services.

> **Status:** the scripts run end to end on synthetic audio with a tiny random model (`--self-test`). They have **not** yet been run with a real Whisper checkpoint or real Iraqi data.

## Plan

1. **Collect data** (see [DATA_SOURCES.md](../DATA_SOURCES.md)):
   - Download MASC from IEEE DataPort and make a CSV of its Iraqi segments with the columns `audio_file,start,end,text,channel_id,country`.
   - Download the Iraqi Dialect TTS Corpus if its clip count is useful.
   - Add our own consented recordings with **new** sentences (not the benchmark ones).
2. **Prepare** the data:
   ```bash
   cp training/sources.example.json training/sources.json   # edit the paths
   python3 training/prepare_data.py --config training/sources.json --out data/prepared
   ```
   This keeps only allowed licenses, converts audio to 16 kHz mono, drops clips under 0.5 s or over 30 s, removes any sentence that is in the benchmark manifests, and splits by speaker so dev and test measure new voices. Check `data/prepared/stats.json`.
3. **Fine-tune** on a GPU:
   ```bash
   python3 -m pip install -r training/requirements-train.txt
   python3 training/finetune_whisper.py --data data/prepared --model openai/whisper-small \
       --out models/whisper-small-iraqi --epochs 5 --batch-size 16 --lr 1e-5 --fp16
   ```
   - Start with `whisper-small` (fits a 16 GB GPU). Try `whisper-large-v3-turbo` later with `--freeze-encoder` if memory is short.
   - With about 13 hours of data, use a low learning rate (1e-5) and few epochs; watch dev WER in `training_report.json` and keep the best checkpoint, which the script does.
4. **Score it on the benchmark** with the same recordings as the commercial services:
   ```bash
   export LOCAL_WHISPER_MODEL=models/whisper-small-iraqi
   python3 stt_benchmark.py --manifest manifest_clinic.csv --audio-dir recordings --out results_clinic --only local_whisper
   ```
   Run the base `openai/whisper-small` the same way to see how much fine-tuning helped.
5. **Share the model** only if every source allows it: CC0 and CC BY allow it with attribution (copy `data/prepared/ATTRIBUTION.md` into the model card); CC BY-SA asks that you share the model under the same license.

Check the code without a GPU or downloads:

```bash
python3 training/finetune_whisper.py --data data/prepared --self-test
```

---

<div dir="rtl">

<a id="arabic"></a>

# تدريب نموذج مفتوح على اللهجة العراقية

الهدف: نكيّف نموذج Whisper مفتوح على اللهجة العراقية باستخدام كلام رخصته مفتوحة أو بموافقة أصحابه فقط، وبعدين نقيسه بنفس المقياس ويا الخدمات التجارية.

> **الحالة:** السكربتات اشتغلت من البداية للنهاية على صوت تجريبي ونموذج صغير عشوائي (`--self-test`). **بعد ما انشغلت** على نموذج Whisper حقيقي أو بيانات عراقية حقيقية.

## الخطة

1. **جمع البيانات** (شوف DATA_SOURCES.md): نزّل MASC من IEEE DataPort وسوّي ملف CSV للمقاطع العراقية، ونزّل مجموعة TTS العراقية إذا عدد مقاطعها مفيد، وضيف تسجيلاتنا بموافقة بجمل **جديدة** مو جمل المقياس.
2. **التجهيز:** انسخ `training/sources.example.json` باسم `sources.json` وعدّل المسارات، وشغّل `prepare_data.py`. السكربت يقبل بس الرخص المسموحة، يحول الصوت لـ 16 كيلوهيرتز، يشيل المقاطع الأقصر من نص ثانية أو الأطول من 30 ثانية، يشيل أي جملة موجودة بالمقياس، ويقسم حسب المتكلم حتى نقيس على أصوات جديدة.
3. **التدريب على GPU:** ابدأ بـ `whisper-small` (يكفيه كارت 16 كيكا)، وبعدين جرب `whisper-large-v3-turbo` ويا `--freeze-encoder` إذا الذاكرة ما تكفي. ويا حوالي 13 ساعة بيانات، خلي معدل التعلم واطي ودورات قليلة، والسكربت يحفظ أحسن نسخة حسب نتيجة الـ dev.
4. **القياس:** حط مسار النموذج بـ `LOCAL_WHISPER_MODEL` وشغّل المقياس بـ `--only local_whisper`، وشغّل النموذج الأصلي بنفس الطريقة حتى تشوف شكد تحسن.
5. **نشر النموذج:** بس إذا كل المصادر تسمح. CC0 وCC BY تسمح ويا الإسناد (انسخ `ATTRIBUTION.md` لصفحة النموذج)، وCC BY-SA تطلب تنشر النموذج بنفس الرخصة.

</div>
