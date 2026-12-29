"""Domain constants: languages, venues, triage rules, callback templates."""
LANGS = {"kn-IN": "Kannada", "hi-IN": "Hindi", "en-IN": "English"}
VENUES = {"clinic": "Clinic", "pharmacy": "Pharmacy", "shop": "Local shop", "lab": "Diagnostics lab"}
URGENCY_META = {
 "critical": {"score": 100, "eta": 0, "sla_min": 2, "label": "Critical — see now"},
 "high": {"score": 75, "eta": 5, "sla_min": 10, "label": "High — today, priority"},
 "normal": {"score": 45, "eta": 15, "sla_min": 30, "label": "Normal — scheduled"},
 "low": {"score": 20, "eta": 30, "sla_min": 60, "label": "Low — can wait"}}
RULES = [
 ("emergency", "critical", 0.97, ["chest pain","breathing difficulty","can't breathe","bleeding","unconscious","heart attack","stroke","seizure","ಎದೆ ನೋವು","ಉಸಿರಾಟ","ರಕ್ತಸ್ರಾವ","ಪ್ರಜ್ಞೆ","छाती में दर्द","सीने में दर्द","सीने में तेज़ दर्द","सांस नहीं","खून बह","बेहोश","behosh","saans nahi","ede novu","usiru kashta"]),
 ("fever_illness", "high", 0.9, ["fever","vomiting","diarrhea","severe pain","high temperature","infection","ಜ್ವರ","ವಾಂತಿ","ಬೇಧಿ","ತೀವ್ರ ನೋವು","बुखार","उल्टी","दस्त","तेज दर्द","bukhar","jwara","ulti","novu jaasti"]),
 ("child_elderly_care", "high", 0.82, ["child","baby","infant","elderly","pregnant","ಮಗು","ಮಗುವಿಗೆ","ಶಿಶು","ವೃದ್ಧ","ಗರ್ಭಿಣಿ","बच्चा","बच्चे","शिशु","बुजुर्ग","गर्भवती","magu","baccha"]),
 ("appointment", "normal", 0.85, ["appointment","doctor","token","consult","checkup","visit","ಅಪಾಯಿಂಟ್ಮೆಂಟ್","ವೈದ್ಯ","ಭೇಟಿ","अपॉइंटमेंट","डॉक्टर","दिखाना","dikhana","beku","nodabeku"]),
 ("medicine_refill", "normal", 0.88, ["medicine","refill","tablet","prescription","pharmacy","ಔಷಧ","ಮಾತ್ರೆ","ದवाई","गोली","दवाई खत्म","dawai","aushadha","goli"]),
 ("lab_report", "normal", 0.8, ["report","blood test","scan","x-ray","result","ವರದಿ","ರಕ್ತ ಪರೀಕ್ಷೆ","रिपोर्ट","खून जांच","varadi"]),
 ("order_pickup", "low", 0.78, ["order","pickup","parcel","delivery","ಆರ್ಡರ್","ऑर्डर","saman","bekagide","parcel beku"]),
 ("billing", "low", 0.78, ["bill","payment","price","refund","cost","ಬಿಲ್","ಬೆಲೆ","बिल","कीमत","paise","bele eshtu"])]
CALLBACK = {
 "kn-IN": "ನಮಸ್ಕಾರ {name}, ನಿಮ್ಮ ಟೋಕನ್ {token}. ಸುಮಾರು {eta} ನಿಮಿಷಗಳಲ್ಲಿ ವೈದ್ಯರು ಕರೆ ಮಾಡುತ್ತಾರೆ. ದಯವಿಟ್ಟು ಫೋನ್ ಹತ್ತಿರ ಇರಿ, ಟೋಕನ್ ಸಂಖ್ಯೆ ನೆನಪಿಡಿ.",
 "hi-IN": "नमस्ते {name}, आपका टोकन {token} है। लगभग {eta} मिनट में डॉक्टर कॉल करेंगे। कृपया फोन पास रखें और टोकन नंबर याद रखें।",
 "en-IN": "Hello {name}, your token is {token}. The doctor will call you in about {eta} minutes. Please keep your phone nearby and remember your token number."}
REJECT = {
 "kn-IN": "ಕ್ಷಮಿಸಿ {name}, ಈಗ ಸ್ಲಾಟ್ ಲಭ್ಯವಿಲ್ಲ. ನಾಳೆ ಬೆಳಿಗ್ಗೆ ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ ಅಥವಾ ತುರ್ತು ಇದ್ದರೆ ನೇರವಾಗಿ ಕ್ಲಿನಿಕ್‌ಗೆ ಬನ್ನಿ.",
 "hi-IN": "माफ़ कीजिए {name}, अभी स्लॉट उपलब्ध नहीं है। कल सुबह फिर कोशिश करें, या ज़रूरी हो तो सीधे क्लिनिक आएं।",
 "en-IN": "Sorry {name}, no slot is available right now. Please try again tomorrow morning, or visit the clinic directly if it is urgent."}
CALLED = {
 "kn-IN": "{name}, ನಿಮ್ಮ ಸರದಿ ಬಂದಿದೆ. ಟೋಕನ್ {token}, ದಯವಿಟ್ಟು ಈಗ ಒಳಗೆ ಬನ್ನಿ.",
 "hi-IN": "{name}, आपकी बारी आ गई है। टोकन {token}, कृपया अभी अंदर आएं।",
 "en-IN": "{name}, it is your turn now. Token {token}, please come in."}
MOCK_TRANSLATE = {
 "ನನಗೆ ಜ್ವರ ಇದೆ, ವೈದ್ಯರನ್ನು ನೋಡಬೇಕು": "I have fever, I need to see a doctor",
 "मुझे बुखार है, डॉक्टर को दिखाना है": "I have fever, I need to see a doctor",
 "ನನ್ನ ಔಷಧ ಮುಗಿದಿದೆ, refill ಬೇಕು": "My medicine is finished, I need a refill",
 "मेरी दवाई खत्म हो गई है": "My medicine is finished",
 "ಎದೆ ನೋವು ಇದೆ, ಉಸಿರಾಟ ಕಷ್ಟ": "I have chest pain and breathing difficulty",
 "मेरे बच्चे को तेज बुखार है": "My child has high fever",
 "nanage jwara ide, doctor nodabeku": "I have fever, I need to see a doctor",
 "mujhe bukhar hai, doctor ko dikhana hai": "I have fever, I need to see a doctor"}
ROMAN_KN = ["nanage","beku","ide","illa","nodabeku","aushadha","jwara","novu","eshtu","bekagide","swalpa"]
ROMAN_HI = ["mujhe","hai","nahi","dawai","bukhar","dikhana","chahiye","mera","meri","khatm","baccha"]
