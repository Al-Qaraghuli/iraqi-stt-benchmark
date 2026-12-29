# Results: <run name>

<!-- Copy this file to results/<YYYY-MM-DD>_<short-name>.md and fill it in.
     Numbers come from summary.json in each output folder.
     انسخ هذا الملف واملأه من ملفات summary.json -->

## Run details / تفاصيل التشغيل

| Field | Value |
| --- | --- |
| Date | YYYY-MM-DD |
| Run by | GitHub username |
| Script version | commit hash |
| Recordings | number of files, number of speakers |
| Speakers | e.g. 2 men, 2 women; age ranges; regions (only with consent) |
| Recording channel | direct phone mic / WhatsApp call / other |
| Audio format | e.g. m4a 44.1 kHz from phone |

## Models used / النماذج المستخدمة

| Provider | Model or locale | Settings changed |
| --- | --- | --- |
| openai | | |
| azure | ar-IQ | |
| elevenlabs | | |

## Summary by provider and domain / الملخص حسب الخدمة والقطاع

Lower WER and CER are better. `understood` = share of recordings with WER ≤ 15%.

| Domain | Provider | Files | Failed | Mean WER | Mean CER | Understood | Median seconds |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| clinic | openai | | | | | | |
| clinic | azure | | | | | | |
| clinic | elevenlabs | | | | | | |
| restaurant | openai | | | | | | |
| restaurant | azure | | | | | | |
| restaurant | elevenlabs | | | | | | |
| market | openai | | | | | | |
| market | azure | | | | | | |
| market | elevenlabs | | | | | | |

## Overall / النتيجة الكلية

| Provider | Files | Mean WER | Mean CER | Understood | Median seconds |
| --- | ---: | ---: | ---: | ---: | ---: |
| openai | | | | | |
| azure | | | | | |
| elevenlabs | | | | | |

## Common errors / الأخطاء الشائعة

Words the providers most often got wrong (reference → what came back), from `results_detail.csv`:

| Reference word | Provider | Transcribed as | Count |
| --- | --- | --- | ---: |
| | | | |

## Notes / ملاحظات

- Anything unusual: noisy recordings, provider errors, rate limits, cost.
