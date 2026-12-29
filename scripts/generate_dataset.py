#!/usr/bin/env python3
"""Generate a deterministic synthetic multilingual patient-request dataset.

6,000 labelled rows (Kannada/Hindi/English, native + romanised) across
8 intents and 4 venues. Synthetic only — no real patient data. Used to
evaluate language detection + triage (scripts/evaluate.py) and to demo
queue behaviour at scale. Regenerate: python3 scripts/generate_dataset.py
"""
import csv, random
from pathlib import Path

OUT = Path(__file__).parent.parent / "data" / "synthetic_requests.csv"
NAMES = ["Lakshmi", "Arjun", "Meera", "Ravi", "Priya", "Anita", "Suresh",
         "Kavya", "Deepa", "Mohan", "Farhan", "Geeta", "Imran", "Divya",
         "Kiran", "Sunita", "Vijay", "Rekha", "Manjunath", "Pooja"]
# (intent, urgency, venue, {language: [templates]})
TEMPLATES = [
    ("emergency", "critical", "clinic", {
        "kn-IN": ["ಎದೆ ನೋವು ಇದೆ, ಉಸಿರಾಟ ಕಷ್ಟ", "ರಕ್ತಸ್ರಾವ ಆಗುತ್ತಿದೆ, ಸಹಾಯ ಮಾಡಿ",
                  "ede novu ide, usiru kashta", "ಅವರು ಪ್ರಜ್ಞೆ ಕಳೆದುಕೊಂಡಿದ್ದಾರೆ"],
        "hi-IN": ["छाती में दर्द है, सांस नहीं आ रही", "खून बह रहा है, मदद करो",
                  "वह बेहोश हो गया है", "saans nahi aa rahi, behosh hai"],
        "en-IN": ["Chest pain and breathing difficulty", "He is unconscious, bleeding",
                  "Possible heart attack, help now", "Seizure happening, emergency"]}),
    ("fever_illness", "high", "clinic", {
        "kn-IN": ["ನನಗೆ ಜ್ವರ ಇದೆ, ವೈದ್ಯರನ್ನು ನೋಡಬೇಕು", "ವಾಂತಿ ಮತ್ತು ಬೇಧಿ ಆಗುತ್ತಿದೆ",
                  "nanage jwara ide, doctor nodabeku", "ತೀವ್ರ ನೋವು ಇದೆ, ಜ್ವರ ಕೂಡ"],
        "hi-IN": ["मुझे बुखार है, डॉक्टर को दिखाना है", "उल्टी और दस्त हो रहे हैं",
                  "mujhe bukhar hai, doctor ko dikhana hai", "तेज दर्द है और बुखार भी"],
        "en-IN": ["I have fever and vomiting", "Severe pain since morning, high temperature",
                  "Diarrhea and fever, need doctor", "Infection in wound, fever"]}),
    ("child_elderly_care", "high", "clinic", {
        "kn-IN": ["ನನ್ನ ಮಗುಗೆ ಜ್ವರ ಇದೆ", "ವೃದ್ಧ ತಂದೆಗೆ ವೈದ್ಯರು ಬೇಕು",
                  "magu ge jwara ide", "ಗರ್ಭಿಣಿ ಪತ್ನಿಗೆ ಚೆಕಪ್ ಬೇಕು"],
        "hi-IN": ["मेरे बच्चे को तेज बुखार है", "बुजुर्ग पिता को डॉक्टर चाहिए",
                  "baccha ko bukhar hai", "गर्भवती पत्नी का चेकअप है"],
        "en-IN": ["My child has high fever", "Elderly father needs a doctor",
                  "Baby is not feeding well", "Pregnant wife needs checkup"]}),
    ("appointment", "normal", "clinic", {
        "kn-IN": ["ವೈದ್ಯರ ಭೇಟಿ ಬೇಕು, ಅಪಾಯಿಂಟ್ಮೆಂಟ್ ಕೊಡಿ", "ನಾಳೆ ವೈದ್ಯರನ್ನು ನೋಡಬೇಕು",
                  "doctor nodabeku, appointment beku", "ಚೆಕಪ್ ಗೆ ಭೇಟಿ ಬೇಕು"],
        "hi-IN": ["डॉक्टर को दिखाना है, अपॉइंटमेंट चाहिए", "कल डॉक्टर से मिलना है",
                  "doctor ko dikhana hai kal", "चेकअप के लिए अपॉइंटमेंट दो"],
        "en-IN": ["Appointment for checkup tomorrow", "Need to consult the doctor",
                  "Book a visit for tomorrow morning", "Token for doctor consultation"]}),
    ("medicine_refill", "normal", "pharmacy", {
        "kn-IN": ["ನನ್ನ ಔಷಧ ಮುಗಿದಿದೆ, refill ಬೇಕು", "ಮಾತ್ರೆ ಮುಗಿದಿದೆ",
                  "aushadha mugidide, refill beku", "ಔಷಧ ಬೇಕು, ಪ್ರಿಸ್ಕ್ರಿಪ್ಷನ್ ಇದೆ"],
        "hi-IN": ["मेरी दवाई खत्म हो गई है", "गोली खत्म हो गई, दवाई चाहिए",
                  "dawai khatm ho gayi hai", "दवाई का refill चाहिए"],
        "en-IN": ["My medicine refill is due", "Tablet finished, need refill",
                  "Prescription refill at pharmacy", "Medicine is over, need more"]}),
    ("lab_report", "normal", "lab", {
        "kn-IN": ["ರಕ್ತ ಪರೀಕ್ಷೆ ವರದಿ ಬೇಕು", "ವರದಿ ಸಿದ್ಧವಿದೆಯೇ",
                  "varadi beku, blood test", "ಸ್ಕ್ಯಾನ್ ವರದಿ ಬೇಕು"],
        "hi-IN": ["खून जांच की रिपोर्ट चाहिए", "रिपोर्ट तैयार है क्या",
                  "report chahiye, blood test ki", "स्कैन रिपोर्ट चाहिए"],
        "en-IN": ["Need blood test report", "Is my scan result ready",
                  "X-ray report please", "Lab report collection"]}),
    ("order_pickup", "low", "shop", {
        "kn-IN": ["ಆರ್ಡರ್ ಸಿದ್ಧವಿದೆಯೇ, parcel ಬೇಕು", "parcel beku, order ready na",
                  "ಸಾಮಾನು ತೆಗೆದುಕೊಳ್ಳಲು ಬಂದಿದ್ದೇನೆ", "ಆರ್ಡರ್ pickup ಮಾಡಬೇಕು"],
        "hi-IN": ["ऑर्डर तैयार है क्या, parcel लेना है", "saman lena hai, order ready hai",
                  "पार्सल pickup करना है", "ऑर्डर लेने आया हूं"],
        "en-IN": ["Order pickup, is parcel ready", "Delivery order collection",
                  "Parcel pickup please", "My order is ready for pickup"]}),
    ("billing", "low", "clinic", {
        "kn-IN": ["ಬಿಲ್ ಎಷ್ಟು? payment ಮಾಡಬೇಕು", "bele eshtu, bill beku",
                  "ಬೆಲೆ ಎಷ್ಟು ಹೇಳಿ", "ಬಿಲ್ ಕೊಡಿ, ಹಣ ಕೊಡುತ್ತೇನೆ"],
        "hi-IN": ["बिल कितना है, payment करना है", "कीमत कितनी है",
                  "paise kitne hue, bill do", "बिल चाहिए, refund भी"],
        "en-IN": ["What is the bill amount, payment ready", "Price and refund query",
                  "Bill payment counter please", "Cost of consultation please"]}),
]
SUFFIX = ["", "", "", " please", " urgently" , " today", " tomorrow",
          " swalpa bega", " jaldi", " dhanyavaada", " shukriya"]


def main(rows=6000, seed=42):
    rng = random.Random(seed)
    out = []
    for i in range(rows):
        intent, urgency, venue, by_lang = TEMPLATES[i % len(TEMPLATES)]
        lang = rng.choice(list(by_lang))
        text = rng.choice(by_lang[lang])
        if rng.random() < 0.35:
            text += rng.choice(SUFFIX)
        out.append({"id": i + 1, "name": rng.choice(NAMES),
                    "age": rng.randint(1, 89), "venue": venue,
                    "language": lang, "intent": intent, "urgency": urgency,
                    "text": text})
    rng.shuffle(out)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(out[0]))
        writer.writeheader()
        writer.writerows(out)
    print(f"wrote {len(out)} rows -> {OUT} ({OUT.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
