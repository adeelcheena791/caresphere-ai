"""What a careful doctor asks first about common complaints.

Add a complaint: one Complaint(...) with the words people use, its warning
signs in each language, after how many days to see a doctor, and who to see.
Have a clinician review every change to the warning signs."""
from typing import NamedTuple


class Complaint(NamedTuple):
    key: str
    words: list
    names: dict
    signs: dict
    days: int           # see a doctor when it lasts longer than this
    doctor: str         # a name from SPECIALTIES, or "doctor"
    search: str         # what to look up in the library


COMPLAINTS = [Complaint(*c) for c in (
    ("headache", ["headache", "head pain", "head hurts", "head is hurting", "migraine", "sar dard", "sar mein dard", "sar dukh", "سر درد", "سر میں درد", "सिरदर्द", "सिर दर्द", "सिर में दर्द"],
     {"en": "headache", "ur": "سر درد", "hi": "सिरदर्द", "roman_ur": "sar dard"},
     {"en": "a sudden very severe headache, stiff neck with fever, confusion, weakness or numbness on one side, vision loss, or a recent head injury",
      "ur": "اچانک بہت شدید سر درد، بخار کے ساتھ گردن کا اکڑ جانا، الجھن، جسم کے ایک طرف کمزوری یا سن ہونا، نظر کا جانا، یا حال ہی میں سر کی چوٹ",
      "hi": "अचानक बहुत तेज़ सिरदर्द, बुखार के साथ गर्दन अकड़ना, उलझन, शरीर के एक तरफ कमज़ोरी या सुन्नपन, नज़र जाना, या हाल में सिर की चोट",
      "roman_ur": "achanak bohat shadeed sar dard, bukhar ke sath gardan akarna, confusion, jism ke ek taraf kamzori ya sunn hona, nazar jana, ya haal hi mein sar ki chot"},
     3, "neurologist", "headache treatment"),
    ("fever", ["fever", "high temperature", "bukhaar", "بخار", "बुखार"],
     {"en": "fever", "ur": "بخار", "hi": "बुखार", "roman_ur": "bukhar"},
     {"en": "trouble breathing, stiff neck, confusion, a rash or bleeding, severe stomach pain, not passing urine, or the person is a baby under 3 months",
      "ur": "سانس میں دشواری، گردن کا اکڑنا، الجھن، جلد پر دانے یا خون بہنا، پیٹ میں شدید درد، پیشاب نہ آنا، یا مریض 3 ماہ سے چھوٹا بچہ ہے",
      "hi": "सांस में तकलीफ, गर्दन अकड़ना, उलझन, दाने या खून बहना, पेट में तेज़ दर्द, पेशाब न आना, या मरीज़ 3 महीने से छोटा बच्चा है",
      "roman_ur": "saans mein dushwari, gardan akarna, confusion, jism par daane ya khoon behna, pet mein shadeed dard, peshab na aana, ya mareez 3 mah se chota bacha hai"},
     3, "doctor", "fever treatment"),
    ("cough", ["cough", "coughing", "khaansi", "کھانسی", "खांसी"],
     {"en": "cough", "ur": "کھانسی", "hi": "खांसी", "roman_ur": "khansi"},
     {"en": "trouble breathing, coughing blood, chest pain, blue lips, high fever, or losing weight without trying",
      "ur": "سانس میں دشواری، کھانسی میں خون، سینے میں درد، ہونٹ نیلے ہونا، تیز بخار، یا بغیر کوشش وزن کم ہونا",
      "hi": "सांस में तकलीफ, खांसी में खून, सीने में दर्द, होंठ नीले होना, तेज़ बुखार, या बिना कोशिश वज़न घटना",
      "roman_ur": "saans mein dushwari, khansi mein khoon, seene mein dard, hont neele hona, tez bukhar, ya baghair koshish wazan kam hona"},
     14, "chest specialist", "cough treatment"),
    ("sore_throat", ["sore throat", "throat pain", "throat hurts", "gale mein dard", "gala kharab", "gale ki kharash", "گلے میں درد", "گلا خراب", "गले में दर्द", "गला खराब"],
     {"en": "sore throat", "ur": "گلے میں درد", "hi": "गले में दर्द", "roman_ur": "gale mein dard"},
     {"en": "trouble breathing or swallowing saliva, drooling, a swollen neck, or not being able to open the mouth",
      "ur": "سانس لینے یا تھوک نگلنے میں دشواری، رال بہنا، گردن کی سوجن، یا منہ نہ کھل پانا",
      "hi": "सांस लेने या थूक निगलने में तकलीफ, लार बहना, गर्दन की सूजन, या मुंह न खुल पाना",
      "roman_ur": "saans lene ya thook nigalne mein dushwari, raal behna, gardan ki sujan, ya munh na khul pana"},
     7, "ear, nose and throat (ENT) specialist", "sore throat treatment"),
    ("stomach_pain", ["stomach pain", "stomach ache", "stomachache", "belly pain", "abdominal pain", "stomach hurts", "pet dard", "pet mein dard", "پیٹ درد", "پیٹ میں درد", "पेट दर्द", "पेट में दर्द"],
     {"en": "stomach pain", "ur": "پیٹ میں درد", "hi": "पेट में दर्द", "roman_ur": "pet mein dard"},
     {"en": "severe pain that does not ease, a hard or swollen belly, vomiting blood, black or bloody stool, high fever, fainting, or possible pregnancy",
      "ur": "شدید درد جو کم نہ ہو، پیٹ کا سخت یا پھولا ہونا، خون کی الٹی، کالا یا خون والا پاخانہ، تیز بخار، بے ہوشی، یا حمل کا امکان",
      "hi": "तेज़ दर्द जो कम न हो, पेट सख्त या फूला होना, खून की उल्टी, काला या खून वाला मल, तेज़ बुखार, बेहोशी, या गर्भ की संभावना",
      "roman_ur": "shadeed dard jo kam na ho, pet sakht ya phoola hona, khoon ki ulti, kala ya khoon wala pakhana, tez bukhar, behoshi, ya hamal ka imkan"},
     2, "stomach and liver specialist", "abdominal pain causes"),
    ("vomiting_diarrhoea", ["vomiting", "throwing up", "nausea", "diarrhea", "diarrhoea", "loose motion", "loose motions", "ulti", "dast", "الٹی", "دست", "उल्टी", "दस्त"],
     {"en": "vomiting or loose motions", "ur": "الٹی یا دست", "hi": "उल्टी या दस्त", "roman_ur": "ulti ya dast"},
     {"en": "blood in vomit or stool, very little urine, a very dry mouth, sunken eyes, unusual sleepiness, severe belly pain, or not being able to keep water down",
      "ur": "الٹی یا پاخانے میں خون، پیشاب بہت کم آنا، منہ بہت خشک، آنکھیں دھنسی ہوئی، غیر معمولی نیند، پیٹ میں شدید درد، یا پانی بھی نہ رکنا",
      "hi": "उल्टी या मल में खून, पेशाब बहुत कम, मुंह बहुत सूखा, आंखें धंसी हुई, असामान्य नींद, पेट में तेज़ दर्द, या पानी भी न रुकना",
      "roman_ur": "ulti ya pakhane mein khoon, peshab bohat kam, munh bohat khushk, aankhen dhansi hui, ghair mamooli neend, pet mein shadeed dard, ya pani bhi na rukna"},
     2, "doctor", "diarrhea treatment"),
    ("back_pain", ["back pain", "backache", "back hurts", "kamar dard", "kamar mein dard", "کمر درد", "کمر میں درد", "कमर दर्द", "कमर में दर्द", "पीठ दर्द"],
     {"en": "back pain", "ur": "کمر درد", "hi": "कमर दर्द", "roman_ur": "kamar dard"},
     {"en": "numbness around the groin, loss of bladder or bowel control, weakness in a leg, fever, or pain after a fall or accident",
      "ur": "رانوں کے درمیان سن ہونا، پیشاب یا پاخانے پر قابو نہ رہنا، ٹانگ میں کمزوری، بخار، یا گرنے یا حادثے کے بعد درد",
      "hi": "जांघों के बीच सुन्नपन, पेशाब या मल पर काबू न रहना, पैर में कमज़ोरी, बुखार, या गिरने या दुर्घटना के बाद दर्द",
      "roman_ur": "raanon ke darmiyan sunn hona, peshab ya pakhane par qaboo na rehna, taang mein kamzori, bukhar, ya girne ya accident ke baad dard"},
     14, "orthopaedic doctor", "back pain treatment"),
    ("joint_pain", ["joint pain", "knee pain", "knee hurts", "shoulder pain", "joint hurts", "jor ka dard", "joron mein dard", "ghutne mein dard", "kandhe mein dard", "جوڑوں میں درد", "گھٹنے میں درد", "जोड़ों में दर्द", "घुटने में दर्द"],
     {"en": "joint pain", "ur": "جوڑ کا درد", "hi": "जोड़ का दर्द", "roman_ur": "jor ka dard"},
     {"en": "a hot, red, very swollen joint, fever, not being able to move it or put weight on it, or a recent injury",
      "ur": "جوڑ کا گرم، سرخ اور بہت سوجا ہونا، بخار، جوڑ ہلا نہ سکنا یا وزن نہ ڈال سکنا، یا حال ہی کی چوٹ",
      "hi": "जोड़ गर्म, लाल और बहुत सूजा होना, बुखार, जोड़ हिला न पाना या वज़न न डाल पाना, या हाल की चोट",
      "roman_ur": "jor ka garam, surkh aur bohat sooja hona, bukhar, jor hila na sakna ya wazan na daal sakna, ya haal hi ki chot"},
     14, "orthopaedic doctor", "joint pain arthritis treatment"),
    ("dizziness", ["dizzy", "dizziness", "vertigo", "lightheaded", "chakkar", "چکر", "चक्कर"],
     {"en": "dizziness", "ur": "چکر آنا", "hi": "चक्कर आना", "roman_ur": "chakkar aana"},
     {"en": "fainting, chest pain, trouble speaking, weakness on one side, double vision, a very fast heartbeat, or a head injury",
      "ur": "بے ہوشی، سینے میں درد، بولنے میں دشواری، ایک طرف کمزوری، دو دو نظر آنا، دل کا بہت تیز دھڑکنا، یا سر کی چوٹ",
      "hi": "बेहोशी, सीने में दर्द, बोलने में तकलीफ, एक तरफ कमज़ोरी, दो-दो दिखना, दिल का बहुत तेज़ धड़कना, या सिर की चोट",
      "roman_ur": "behoshi, seene mein dard, bolne mein dushwari, ek taraf kamzori, do do nazar aana, dil ka bohat tez dharakna, ya sar ki chot"},
     3, "doctor", "dizziness vertigo treatment"),
    ("tiredness", ["tired all the time", "always tired", "very tired", "feel tired", "feeling tired", "fatigue", "no energy", "thakan", "kamzori", "تھکاوٹ", "تھکن", "کمزوری", "थकान", "कमजोरी"],
     {"en": "tiredness", "ur": "تھکاوٹ", "hi": "थकान", "roman_ur": "thakawat"},
     {"en": "trouble breathing, chest pain, fainting, heavy bleeding, fast weight loss, or thoughts of harming yourself",
      "ur": "سانس میں دشواری، سینے میں درد، بے ہوشی، بہت زیادہ خون بہنا، تیزی سے وزن گرنا، یا خود کو نقصان پہنچانے کے خیالات",
      "hi": "सांस में तकलीफ, सीने में दर्द, बेहोशी, बहुत खून बहना, तेज़ी से वज़न घटना, या खुद को नुकसान पहुंचाने के विचार",
      "roman_ur": "saans mein dushwari, seene mein dard, behoshi, bohat zyada khoon behna, tezi se wazan girna, ya khud ko nuqsan pohnchane ke khayal"},
     14, "doctor", "fatigue causes"),
)]
BY_KEY = {c.key: c for c in COMPLAINTS}

TEXT = {
    "ask": {
        "en": "I am sorry to hear about the {name}. Let me ask what a doctor would ask first. How long have you had it? How strong is it from 1 to 10? "
              "And do you have any of these: {signs}? You can answer in one message, for example \"2 days, 5 out of 10, no\".",
        "ur": "{name} کا سن کر افسوس ہوا۔ میں وہی پوچھوں گی جو ڈاکٹر سب سے پہلے پوچھتا ہے۔ یہ کب سے ہے؟ 1 سے 10 تک کتنا شدید ہے؟ "
              "اور کیا ان میں سے کچھ ہے: {signs}؟ ایک ہی پیغام میں جواب دیں، مثلاً \"2 دن، 10 میں سے 5، نہیں\"۔",
        "hi": "{name} के बारे में सुनकर अफ़सोस हुआ। मैं वही पूछूंगी जो डॉक्टर सबसे पहले पूछते हैं। यह कब से है? 1 से 10 तक कितना तेज़ है? "
              "और क्या इनमें से कुछ है: {signs}? एक ही संदेश में जवाब दें, जैसे \"2 दिन, 10 में से 5, नहीं\"।",
        "roman_ur": "{name} ka sun kar afsos hua. Main wohi poochungi jo doctor sab se pehle poochta hai. Yeh kab se hai? 1 se 10 tak kitna shadeed hai? "
                    "Aur kya in mein se kuch hai: {signs}? Ek hi message mein jawab dein, jaise \"2 din, 10 mein se 5, nahi\"."},
    "ask_signs": {
        "en": "Thank you. One more important thing, please answer yes or no. Do you have any of these: {signs}?",
        "ur": "شکریہ۔ ایک اور اہم بات، ہاں یا نہیں میں بتائیں۔ کیا ان میں سے کچھ ہے: {signs}؟",
        "hi": "धन्यवाद। एक और ज़रूरी बात, हां या नहीं में बताएं। क्या इनमें से कुछ है: {signs}?",
        "roman_ur": "Shukriya. Ek aur zaroori baat, haan ya nahi mein batayein. Kya in mein se kuch hai: {signs}?"},
    "urgent": {
        "en": "Thank you for telling me. Those signs need a doctor now, so please go to a hospital or clinic today and do not wait. If it gets worse, call emergency: "
              "Pakistan 1122 or 115, India 112, USA 911, UK 999. Write \"nearest hospital\" and I will show hospitals on the map.",
        "ur": "بتانے کا شکریہ۔ ان علامات میں ابھی ڈاکٹر کو دکھانا ضروری ہے، براہ کرم آج ہی ہسپتال یا کلینک جائیں، انتظار نہ کریں۔ طبیعت بگڑے تو ایمرجنسی پر کال کریں: پاکستان 1122 یا 115، بھارت 112۔ \"قریبی ہسپتال\" لکھیں، میں نقشے پر دکھا دوں گی۔",
        "hi": "बताने के लिए धन्यवाद। इन लक्षणों में अभी डॉक्टर को दिखाना ज़रूरी है, कृपया आज ही अस्पताल या क्लिनिक जाएं, इंतज़ार न करें। तबीयत बिगड़े तो इमरजेंसी पर कॉल करें: भारत 112, पाकिस्तान 1122 या 115। \"नज़दीकी अस्पताल\" लिखें, मैं नक्शे पर दिखा दूंगी।",
        "roman_ur": "Batane ka shukriya. In alamaat mein abhi doctor ko dikhana zaroori hai, baraye meharbani aaj hi hospital ya clinic jayein, intezar na karein. Tabiyat bigre to emergency par call karein: Pakistan 1122 ya 115, India 112. \"qareebi hospital\" likhein, main map par dikha doongi."},
    "calm": {
        "en": "Thank you, that helps. You have none of the main warning signs, which is reassuring.",
        "ur": "شکریہ، اس سے مدد ملی۔ خطرے کی بڑی علامات نہیں ہیں، یہ اچھی بات ہے۔",
        "hi": "धन्यवाद, इससे मदद मिली। खतरे के बड़े लक्षण नहीं हैं, यह अच्छी बात है।",
        "roman_ur": "Shukriya, is se madad mili. Khatre ki bari alamaat nahi hain, yeh achi baat hai."},
    "see_soon": {
        "en": "Because it is strong or has lasted a while, please see a {doctor} in the next day or two.",
        "ur": "چونکہ تکلیف شدید ہے یا کافی دن سے ہے، براہ کرم ایک دو دن میں ڈاکٹر ({doctor}) کو دکھائیں۔",
        "hi": "क्योंकि तकलीफ तेज़ है या कई दिनों से है, कृपया एक-दो दिन में डॉक्टर ({doctor}) को दिखाएं।",
        "roman_ur": "Kyunke takleef shadeed hai ya kafi din se hai, baraye meharbani ek do din mein doctor ({doctor}) ko dikhayein."},
    "watch": {
        "en": "See a {doctor} if it lasts more than {days} days, gets worse, or any of those warning signs appear. Rest and drink enough water. Do you have any long-term illness, or are you taking any medicine?",
        "ur": "اگر یہ {days} دن سے زیادہ رہے، بڑھ جائے، یا ان میں سے کوئی علامت ظاہر ہو تو ڈاکٹر ({doctor}) کو دکھائیں۔ آرام کریں اور پانی مناسب پیئیں۔ کیا آپ کو کوئی پرانی بیماری ہے یا کوئی دوا لے رہے ہیں؟",
        "hi": "अगर यह {days} दिन से ज़्यादा रहे, बढ़े, या इनमें से कोई लक्षण दिखे तो डॉक्टर ({doctor}) को दिखाएं। आराम करें और पर्याप्त पानी पिएं। क्या आपको कोई पुरानी बीमारी है या कोई दवा ले रहे हैं?",
        "roman_ur": "Agar yeh {days} din se zyada rahe, barh jaye, ya in mein se koi alamat zahir ho to doctor ({doctor}) ko dikhayein. Aaram karein aur pani munasib piyein. Kya aap ko koi purani bimari hai ya koi dawa le rahe hain?"},
}

# Everyday talk: ([phrases], {language: answer}). Used for facts about the app
# always, and for the rest when no language model is connected.
IDENTITY = [
    (["are you a doctor", "are you a real doctor", "are you human", "are you real", "are you a robot", "are you ai", "kya aap doctor hain", "kya tum doctor ho", "kya aap insan", "کیا آپ ڈاکٹر ہیں", "کیا آپ انسان", "क्या आप डॉक्टर हैं", "क्या आप इंसान"],
     {"en": "I am an AI health companion, not a human doctor. I can listen, ask the questions a doctor would ask, explain trusted medical information and help you find a real doctor when you need one.",
      "ur": "میں ایک اے آئی ہیلتھ ساتھی ہوں، انسانی ڈاکٹر نہیں۔ میں آپ کی بات سن سکتی ہوں، ڈاکٹر جیسے سوال پوچھ سکتی ہوں، مستند معلومات سمجھا سکتی ہوں اور اصل ڈاکٹر ڈھونڈنے میں مدد کر سکتی ہوں۔",
      "hi": "मैं एक एआई हेल्थ साथी हूं, इंसानी डॉक्टर नहीं। मैं आपकी बात सुन सकती हूं, डॉक्टर जैसे सवाल पूछ सकती हूं, भरोसेमंद जानकारी समझा सकती हूं और असली डॉक्टर ढूंढने में मदद कर सकती हूं।",
      "roman_ur": "Main ek AI health companion hoon, insani doctor nahi. Main aap ki baat sun sakti hoon, doctor jaise sawal pooch sakti hoon, mustanad maloomat samjha sakti hoon aur asal doctor dhoondne mein madad kar sakti hoon."}),
    (["who made you", "who created you", "who built you", "your founder", "who is your owner", "tumhe kis ne banaya", "aap ko kis ne banaya", "آپ کو کس نے بنایا", "आपको किसने बनाया"],
     {"en": "CareSphere AI was founded by Muhammad Adeel from Layyah, Pakistan.", "ur": "کیئر اسفیئر اے آئی کے بانی محمد عدیل ہیں، جن کا تعلق لیہ، پاکستان سے ہے۔",
      "hi": "केयरस्फीयर एआई के संस्थापक मुहम्मद अदील हैं, जो लय्याह, पाकिस्तान से हैं।", "roman_ur": "CareSphere AI ke founder Muhammad Adeel hain, jin ka taluq Layyah, Pakistan se hai."}),
]
SMALL_TALK = [
    (["how are you", "how are you doing", "how r u", "whats up", "kya haal hai", "kaise ho", "kaisi ho", "aap kaise hain", "aap kaisi hain", "کیسے ہو", "کیا حال ہے", "آپ کیسے ہیں", "आप कैसे हैं", "क्या हाल है", "कैसे हो"],
     {"en": "I am doing well, thank you for asking! How are you feeling today, in body and in mood?", "ur": "میں ٹھیک ہوں، پوچھنے کا شکریہ! آپ بتائیں، آج آپ کی طبیعت اور موڈ کیسا ہے؟",
      "hi": "मैं ठीक हूं, पूछने के लिए धन्यवाद! आप बताएं, आज आपकी तबीयत और मन कैसा है?", "roman_ur": "Main theek hoon, poochne ka shukriya! Aap batayein, aaj aap ki tabiyat aur mood kaisa hai?"}),
    (["i am fine", "im fine", "i am good", "im good", "i feel good", "main theek hoon", "theek hoon", "میں ٹھیک ہوں", "मैं ठीक हूं"],
     {"en": "I am glad to hear that! Is there anything about your health, food or exercise you would like to improve? I can build you a weekly gym and food plan too.",
      "ur": "یہ سن کر خوشی ہوئی! کیا صحت، غذا یا ورزش میں کچھ بہتر کرنا چاہتے ہیں؟ میں ہفتہ وار جم اور غذا کا پلان بھی بنا سکتی ہوں۔",
      "hi": "यह सुनकर खुशी हुई! क्या सेहत, खाने या कसरत में कुछ बेहतर करना चाहते हैं? मैं हफ्ते का जिम और खाने का प्लान भी बना सकती हूं।",
      "roman_ur": "Yeh sun kar khushi hui! Kya sehat, ghiza ya warzish mein kuch behtar karna chahte hain? Main hafte ka gym aur khane ka plan bhi bana sakti hoon."}),
    (["i am sad", "im sad", "i feel sad", "i am lonely", "i feel lonely", "i am stressed", "i feel stressed", "im stressed", "feeling low", "main udaas hoon", "main pareshan hoon", "dil udaas", "میں اداس ہوں", "میں پریشان ہوں", "मैं उदास हूं", "मैं परेशान हूं"],
     {"en": "I am sorry you are feeling this way, and I am glad you told me. Would you like to tell me what has been weighing on you, and how long it has been going on? Talking to someone you trust today can help too. "
            "If it has lasted more than two weeks, or you ever feel unsafe, please speak to a doctor.",
      "ur": "مجھے افسوس ہے کہ آپ ایسا محسوس کر رہے ہیں، اچھا کیا کہ بتایا۔ کیا آپ بتانا چاہیں گے کہ کیا بات پریشان کر رہی ہے اور کب سے ہے؟ آج کسی بھروسے والے شخص سے بات کریں۔ اگر یہ دو ہفتے سے زیادہ ہو، یا آپ خود کو غیر محفوظ محسوس کریں، تو ڈاکٹر سے بات کریں۔",
      "hi": "मुझे अफ़सोस है कि आप ऐसा महसूस कर रहे हैं, अच्छा किया कि बताया। क्या आप बताना चाहेंगे कि क्या बात परेशान कर रही है और कब से? आज किसी भरोसेमंद व्यक्ति से बात करें। अगर यह दो हफ्ते से ज़्यादा हो, या आप खुद को असुरक्षित महसूस करें, तो डॉक्टर से बात करें।",
      "roman_ur": "Mujhe afsos hai ke aap aisa mehsoos kar rahe hain, acha kiya ke bataya. Kya aap batana chahenge ke kya baat pareshan kar rahi hai aur kab se? Aaj kisi bharose wale shakhs se baat karein. Agar yeh do hafte se zyada ho, ya aap khud ko ghair mehfooz mehsoos karein, to doctor se baat karein."}),
    (["tell me a joke", "joke", "make me laugh", "lateefa", "latifa", "koi joke", "لطیفہ", "चुटकुला"],
     {"en": "Why did the skeleton skip the party? It had no body to go with! Laughing is good for you. What else can I do?", "ur": "مریض: ڈاکٹر صاحب، مجھے بھولنے کی بیماری ہے۔ ڈاکٹر: کب سے؟ مریض: کیا کب سے؟ 😊",
      "hi": "मरीज़: डॉक्टर साहब, मुझे भूलने की बीमारी है। डॉक्टर: कब से? मरीज़: क्या कब से? 😊", "roman_ur": "Mareez: Doctor sahib, mujhe bhoolne ki bimari hai. Doctor: Kab se? Mareez: Kya kab se? 😊"}),
    (["good night", "shab bakhair", "شب بخیر", "शुभ रात्रि"],
     {"en": "Good night! Try to sleep 7 to 9 hours and keep the phone away from the bed.", "ur": "شب بخیر! 7 سے 9 گھنٹے سونے کی کوشش کریں اور فون بستر سے دور رکھیں۔",
      "hi": "शुभ रात्रि! 7 से 9 घंटे सोने की कोशिश करें और फोन बिस्तर से दूर रखें।", "roman_ur": "Shab bakhair! 7 se 9 ghante sone ki koshish karein aur phone bistar se door rakhein."}),
    (["motivate me", "motivation", "i am lazy", "i feel lazy", "himmat", "ہمت", "प्रेरणा"],
     {"en": "Start tiny: ten minutes of walking today is a real win, and tomorrow is easier. You do not need to be perfect, only to begin. Shall I make you a simple weekly plan?",
      "ur": "چھوٹا آغاز کریں: آج صرف دس منٹ کی واک بھی کامیابی ہے۔ کامل ہونا ضروری نہیں، شروع کرنا ضروری ہے۔ کیا میں آسان ہفتہ وار پلان بنا دوں؟",
      "hi": "छोटी शुरुआत करें: आज सिर्फ दस मिनट की सैर भी जीत है। परफेक्ट होना ज़रूरी नहीं, शुरू करना ज़रूरी है। क्या मैं हफ्ते का आसान प्लान बना दूं?",
      "roman_ur": "Chota aghaz karein: aaj sirf das minute ki walk bhi kamyabi hai. Perfect hona zaroori nahi, shuru karna zaroori hai. Kya main asaan hafte ka plan bana doon?"}),
]
