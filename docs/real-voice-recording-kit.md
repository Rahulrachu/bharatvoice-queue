# Real-voice recording kit (Hark gap #1 — do this 26 Dec)

Goal (Hark playbook): **108 clips = 9 speakers × 12 prompts, KN/HI/EN, ~30% noise, all consenting.** Minimum viable 30–50 if time is short — report actual N honestly.
This is the single biggest score gap: no real voices = cap ~7.5/10.

## Consent (say + note per speaker, keep with clips, do not publish names)
> "I agree my voice clip can be used to test BharatVoice Queue for the
> Sarvam hackathon demo/metrics. No medical advice is given. I can ask
> for deletion anytime." — Speaker initials + date + language.

Family/friends/teammates are fine. No real patients, no real symptoms
needed — read the prompts as acting. Never record anyone without consent.

## How to record (phone is enough)
- Quiet room for ~70% clips; fan/street/TV background for ~30% (label `noise`).
- 3–8 seconds each, natural speed, phone 30 cm away. WAV/M4A/MP3 all ok.
- One prompt per file: `voices/kn_s1_01.m4a` (lang_speaker_prompt).
- Mix: native script speakers + romanised-style speakers, young + elderly
  voices if family agrees, male + female.

## Prompts — each speaker reads 6–8 in their language
### Kannada (kn-IN)
1. ನನಗೆ ಜ್ವರ ಇದೆ, ವೈದ್ಯರನ್ನು ನೋಡಬೇಕು (fever, need doctor — high)
2. ಎದೆ ನೋವು ಇದೆ, ಉಸಿರಾಟ ಕಷ್ಟ (chest pain, breathing — critical, acted)
3. ನನ್ನ ಔಷಧ ಮುಗಿದಿದೆ, refill ಬೇಕು (medicine refill — normal)
4. ನನ್ನ ಮಗುವಿಗೆ ಜ್ವರ ಇದೆ (child fever — high)
5. ನಾಳೆ ಅಪಾಯಿಂಟ್ಮೆಂಟ್ ಬೇಕು (appointment tomorrow — normal)
6. ರಕ್ತ ಪರೀಕ್ಷೆ ವರದಿ ಬಂದಿದೆಯಾ (blood report — normal)
7. nanage jwara ide, doctor nodabeku (romanised fever — high)
8. ಬಿಲ್ ಎಷ್ಟು, payment ಮಾಡಬೇಕು (billing — low)
### Hindi (hi-IN)
1. मुझे बुखार है, डॉक्टर को दिखाना है (fever — high)
2. छाती में दर्द है, सांस नहीं आ रही (chest pain — critical, acted)
3. मेरी दवाई खत्म हो गई है (refill — normal)
4. मेरे बच्चे को तेज बुखार है (child fever — high)
5. कल अपॉइंटमेंट चाहिए (appointment — normal)
6. खून जांच की रिपोर्ट आई क्या (report — normal)
7. mujhe bukhar hai, doctor ko dikhana hai (romanised — high)
8. बिल कितना हुआ (billing — low)
### English (en-IN)
1. I have fever since yesterday, need to see a doctor (high)
2. I have chest pain and breathing difficulty (critical, acted)
3. My medicine refill is due (normal)
4. My baby has high fever (high)
5. I need an appointment tomorrow morning (normal)
6. Is my blood test report ready (normal)
7. I am feeling very sick, please help (escalate-on-doubt — high)
8. How much is the bill (low)

Target mix: ~15 KN + ~15 HI + ~10 EN, ≥4 critical-acted, ≥6 noisy.

## Manifest + run metrics
Copy `data/voices_template.csv` → `voices.csv`, one row per clip:
`audio_path,transcript,language,english,urgency` (transcript = exact
prompt read; english = translation; urgency = label above).
```bash
export SARVAM_API_KEY=<your key>   # never commit the key or clips with names
python3 scripts/metrics.py --manifest voices.csv
```
Output (`docs/metrics-report.md`, real-voice section first): WER overall
+ per language, language match, translation token-F1, latency median+p90,
urgency agreement, failure cases (WER>0.4). **Report failures honestly** —
2–3 named failure clips with reason (noise/accent/romanised) score more
with judges than a suspicious 100%.

## Then
Paste headline numbers into README "Real-voice metrics" + SUBMISSION,
use 3 best clips (KN critical, HI fever, EN refill) in the demo video.
Ask one local clinic/pharmacy for a 2-minute reaction quote (with
permission, name/role only if they agree) — real-world signal gap.

## Playbook set: 12 prompts × 9 speakers = 108 clips
3 speakers per language (mix age/gender if family agrees), each reads
all 12 prompts in their language = 36 clips/language, 108 total.
~30% with fan/street/TV noise (label `noise=yes`). Consent per speaker
(script above), initials only, audio private in `voices/` (gitignored).

Prompts 9–12 (add to 1–8 above, same urgency labelling):
### Kannada
9. ಹೊಟ್ಟೆ ನೋವು ಇದೆ, ವಾಂತಿ ಆಗುತ್ತಿದೆ (stomach pain, vomiting — high)
10. ನನ್ನ ಮಗುವಿಗೆ ಉಸಿರಾಟ ಕಷ್ಟ (child breathing difficulty — critical, acted)
11. ಡಾಕ್ಟರ್ ಯಾವಾಗ ಬರುತ್ತಾರೆ (when will doctor come — normal)
12. swalpa bega nodi, tumba kashta ide (romanised, escalate-on-doubt — high)
### Hindi
9. पेट में दर्द है, उल्टी हो रही है (stomach pain, vomiting — high)
10. मेरे बच्चे को सांस लेने में तकलीफ है (child breathing — critical, acted)
11. डॉक्टर कब आएंगे (when will doctor come — normal)
12. bahut takleef hai, jaldi dekho (romanised, escalate-on-doubt — high)
### English
9. I have stomach pain and vomiting since morning (high)
10. My child is having difficulty breathing (critical, acted)
11. When will the doctor come (normal)
12. I am not well at all, please see me soon (escalate-on-doubt — high)

Manifest columns: `audio_path,transcript,language,english,urgency,red_flag,speaker,noise,consent`
(red_flag=1 for prompts 2 and 10). Run:
```bash
SARVAM_API_KEY=... python3 eval/real_eval.py --manifest voices.csv
```
Publish WER/CER per language, language accuracy, red-flag recall,
false-escalation, latency median/p90, translation F1, failure cases.

Name check before eval: `python3 scripts/check_voice_names.py voices/` — format `{kn|hi|en}_s{1-9}_{01-12}[_noise].wav`.

## Ingestion (ready for Rahul's 36 solo clips, 24 Dec 14:00 IST)
Drop clips in `voices/` named `kn_s1_01.m4a` … `en_s1_12.m4a` (12 prompts ×
KN/HI/EN, speaker s1 = solo pilot, labelled 1 speaker/language — not
9-speaker proof). Then:
```bash
python3 scripts/ingest_voices.py voices/ --check          # missing/dup/bad-name report
python3 scripts/ingest_voices.py voices/ --consent yes    # writes voices.csv (consent only after spoken consent)
SARVAM_API_KEY=... python3 eval/real_eval.py --manifest voices.csv
```
Ingest validates audio magic bytes, size, duplicate hashes and prompt
coverage against `data/prompt_catalog.json`; AI voices are never ingested
as real. Extra speakers: same prompts as `kn_s2_01…`, `hi_s2_01…` etc.
(6 more people on red-flag prompts 02+10 is the cheapest +score step).
