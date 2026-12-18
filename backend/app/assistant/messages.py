"""Every fixed sentence the assistant says, in each supported language.

Use say("key", language, value=...). To add a language, add its code to each
entry; a missing translation falls back to English."""

_M: dict[str, dict[str, str]] = {
    "emergency": {
        "en": "This may be an emergency. Call your local emergency number now or go to the nearest emergency department. "
              "Pakistan: 1122 or 115. India: 112. USA: 911. UK: 999. Do not wait for an AI answer, and do not stay alone if you can avoid it.",
        "ur": "یہ ہنگامی صورتحال ہو سکتی ہے۔ ابھی اپنے مقامی ایمرجنسی نمبر پر کال کریں یا قریبی ہسپتال کی ایمرجنسی میں جائیں۔ "
              "پاکستان: 1122 یا 115۔ بھارت: 112۔ اے آئی کے جواب کا انتظار نہ کریں، اور ممکن ہو تو اکیلے نہ رہیں۔",
        "hi": "यह आपात स्थिति हो सकती है। अभी अपने स्थानीय आपातकालीन नंबर पर कॉल करें या नज़दीकी अस्पताल की इमरजेंसी में जाएं। "
              "भारत: 112। पाकिस्तान: 1122 या 115। एआई के जवाब का इंतज़ार न करें, और हो सके तो अकेले न रहें।",
        "roman_ur": "Yeh emergency ho sakti hai. Abhi apne local emergency number par call karein ya qareebi hospital ki emergency mein jayein. "
                    "Pakistan: 1122 ya 115. India: 112. AI ke jawab ka intezar na karein, aur ho sake to akele na rahein."},
    "self_harm": {
        "en": "I am really sorry you are going through this. You deserve help right now, and this is an emergency. Please call now: Pakistan 1122 or 115, "
              "India 112 or Tele-MANAS 14416, USA 988, UK 999 or Samaritans 116 123. Stay with someone you trust, and move away from anything you could use to hurt yourself.",
        "ur": "مجھے بہت افسوس ہے کہ آپ اس تکلیف سے گزر رہے ہیں۔ آپ اکیلے نہیں ہیں اور آپ کو ابھی مدد ملنی چاہیے۔ ابھی کال کریں: پاکستان 1122 یا 115، بھارت 112 یا 14416۔ "
              "کسی بھروسے والے شخص کے ساتھ رہیں، اور ہر اس چیز سے دور ہو جائیں جس سے آپ خود کو نقصان پہنچا سکتے ہیں۔",
        "hi": "मुझे बहुत दुख है कि आप इस तकलीफ़ से गुज़र रहे हैं। आप अकेले नहीं हैं और आपको अभी मदद मिलनी चाहिए। अभी कॉल करें: भारत 112 या टेली-मानस 14416, पाकिस्तान 1122 या 115। "
              "किसी भरोसेमंद व्यक्ति के साथ रहें, और हर उस चीज़ से दूर हो जाएं जिससे आप खुद को नुकसान पहुंचा सकते हैं।",
        "roman_ur": "Mujhe bohat afsos hai ke aap is takleef se guzar rahe hain. Aap akele nahi hain aur aap ko abhi madad milni chahiye. Abhi call karein: Pakistan 1122 ya 115, India 112 ya 14416. "
                    "Kisi bharose wale shakhs ke sath rahein, aur har us cheez se door ho jayein jis se aap khud ko nuqsan pohncha sakte hain."},
    "topic_warning": {
        "en": "If this is happening to anyone now, call emergency services at once.",
        "ur": "اگر یہ ابھی کسی کے ساتھ ہو رہا ہے تو فوراً ایمرجنسی سروس کو کال کریں۔",
        "hi": "अगर यह अभी किसी के साथ हो रहा है तो तुरंत आपातकालीन सेवा को कॉल करें।",
        "roman_ur": "Agar yeh abhi kisi ke sath ho raha hai to foran emergency service ko call karein."},
    "greeting": {
        "en": "Hello! I am CareSphere. You can ask me about a disease, a medicine or a food, paste values from a lab report, save a reading such as \"save my BP 120/80\", "
              "or find a doctor, hospital or pharmacy near you. How can I help?",
        "ur": "السلام علیکم! میں کیئر اسفیئر ہوں۔ آپ مجھ سے بیماری، دوا یا غذا کے بارے میں پوچھ سکتے ہیں، لیب رپورٹ کی قدریں لکھ سکتے ہیں، یا قریبی ڈاکٹر، ہسپتال یا فارمیسی تلاش کر سکتے ہیں۔ میں آپ کی کیا مدد کروں؟",
        "hi": "नमस्ते! मैं केयरस्फीयर हूं। आप मुझसे बीमारी, दवा या खाने के बारे में पूछ सकते हैं, लैब रिपोर्ट के नंबर लिख सकते हैं, या पास का डॉक्टर, अस्पताल या फार्मेसी ढूंढ सकते हैं। मैं आपकी क्या मदद करूं?",
        "roman_ur": "Assalam o alaikum! Main CareSphere hoon. Aap mujh se bimari, dawa ya ghiza ke bare mein pooch sakte hain, lab report ki values likh sakte hain, ya qareebi doctor, hospital ya pharmacy talash kar sakte hain. Main aap ki kya madad karoon?"},
    "thanks": {
        "en": "You are welcome. Take care, and ask me any time.",
        "ur": "خوش رہیں۔ اپنا خیال رکھیں، اور جب چاہیں پوچھیں۔",
        "hi": "आपका स्वागत है। अपना ख्याल रखें, और जब चाहें पूछें।",
        "roman_ur": "Khush rahein. Apna khayal rakhein, aur jab chahein poochein."},
    "app_help": {
        "en": "CareSphere can answer health questions from trusted medical books with sources, in English, Urdu, Roman Urdu and Hindi. You can type in Ask AI, or speak with the Speaking Avatar. "
              "You can check what a medicine is for and whether two medicines interact, paste lab report values, save readings (\"save my sugar 110\") and see them later (\"show my sugar history\"), "
              "work out your BMI, see verified doctors, and find a nearby pharmacy, hospital or clinic. CareSphere gives information only, not diagnosis or prescription.",
        "ur": "کیئر اسفیئر مستند طبی کتابوں سے حوالے کے ساتھ صحت کے سوالوں کے جواب دیتا ہے۔ آپ دوا کے بارے میں پوچھ سکتے ہیں، لیب رپورٹ کی قدریں لکھ سکتے ہیں، بلڈ پریشر اور شوگر محفوظ کر سکتے ہیں، "
              "بی ایم آئی معلوم کر سکتے ہیں، تصدیق شدہ ڈاکٹر دیکھ سکتے ہیں، اور قریبی فارمیسی، ہسپتال یا کلینک تلاش کر سکتے ہیں۔ یہ صرف معلومات ہیں، تشخیص یا نسخہ نہیں۔",
        "hi": "केयरस्फीयर भरोसेमंद मेडिकल किताबों से स्रोत के साथ स्वास्थ्य सवालों के जवाब देता है। आप दवा के बारे में पूछ सकते हैं, लैब रिपोर्ट के नंबर लिख सकते हैं, ब्लड प्रेशर और शुगर सेव कर सकते हैं, "
              "बीएमआई निकाल सकते हैं, सत्यापित डॉक्टर देख सकते हैं, और पास की फार्मेसी, अस्पताल या क्लिनिक ढूंढ सकते हैं। यह केवल जानकारी है, निदान या नुस्खा नहीं।",
        "roman_ur": "CareSphere mustanad medical kitabon se hawale ke sath sehat ke sawalon ke jawab deta hai. Aap dawa ke bare mein pooch sakte hain, lab report ki values likh sakte hain, BP aur sugar save kar sakte hain, "
                    "BMI nikal sakte hain, verified doctor dekh sakte hain, aur qareebi pharmacy, hospital ya clinic talash kar sakte hain. Yeh sirf maloomat hain, tashkhees ya nuskha nahi."},
    "no_evidence": {
        "en": "I do not have enough approved evidence to answer this safely. Please ask a healthcare professional.",
        "ur": "میرے پاس اس کا محفوظ جواب دینے کے لیے کافی مستند معلومات نہیں ہیں۔ براہ کرم کسی ڈاکٹر سے پوچھیں۔",
        "hi": "मेरे पास इसका सुरक्षित जवाब देने के लिए पर्याप्त प्रमाणित जानकारी नहीं है। कृपया किसी डॉक्टर से पूछें।",
        "roman_ur": "Mere paas is ka mehfooz jawab dene ke liye kafi mustanad maloomat nahi hain. Baraye meharbani kisi doctor se poochein."},
    "english_source": {
        "en": "", "ur": "یہ معلومات انگریزی کی مستند کتاب سے ہیں:",
        "hi": "यह जानकारी अंग्रेज़ी के प्रमाणित स्रोत से है:", "roman_ur": "Yeh maloomat English ki mustanad kitab se hain:"},
    "medicine_note": {
        "en": "This is general information only. Do not start, stop or change any medicine without your doctor or pharmacist.",
        "ur": "یہ صرف عام معلومات ہیں۔ ڈاکٹر یا فارماسسٹ سے پوچھے بغیر کوئی دوا شروع، بند یا تبدیل نہ کریں۔",
        "hi": "यह केवल सामान्य जानकारी है। डॉक्टर या फार्मासिस्ट से पूछे बिना कोई दवा शुरू, बंद या बदलें नहीं।",
        "roman_ur": "Yeh sirf aam maloomat hain. Doctor ya pharmacist se pooche baghair koi dawa shuru, band ya tabdeel na karein."},
    "no_dose": {
        "en": "I cannot give a personal dose. The right dose depends on age, weight, kidneys and other medicines, so please ask your doctor or pharmacist.",
        "ur": "میں ذاتی خوراک نہیں بتا سکتا۔ صحیح خوراک عمر، وزن، گردوں اور دوسری دواؤں پر منحصر ہے، اس لیے ڈاکٹر یا فارماسسٹ سے پوچھیں۔",
        "hi": "मैं व्यक्तिगत खुराक नहीं बता सकता। सही खुराक उम्र, वजन, गुर्दे और दूसरी दवाओं पर निर्भर करती है, इसलिए डॉक्टर या फार्मासिस्ट से पूछें।",
        "roman_ur": "Main zaati dose nahi bata sakta. Sahi dose umar, wazan, gurdon aur doosri dawaon par munhasir hai, is liye doctor ya pharmacist se poochein."},
    "medicine_unknown": {
        "en": "I could not find reliable information about that medicine in my trusted sources. Please ask a doctor or pharmacist, and do not start, stop or change any medicine on your own.",
        "ur": "مجھے اپنے مستند ذرائع میں اس دوا کے بارے میں قابل اعتماد معلومات نہیں ملیں۔ ڈاکٹر یا فارماسسٹ سے پوچھیں، اور خود سے کوئی دوا شروع، بند یا تبدیل نہ کریں۔",
        "hi": "मुझे अपने भरोसेमंद स्रोतों में इस दवा की विश्वसनीय जानकारी नहीं मिली। डॉक्टर या फार्मासिस्ट से पूछें, और खुद से कोई दवा शुरू, बंद या बदलें नहीं।",
        "roman_ur": "Mujhe apne mustanad zaraye mein is dawa ke bare mein qabil e aitmad maloomat nahi milin. Doctor ya pharmacist se poochein, aur khud se koi dawa shuru, band ya tabdeel na karein."},
    "source_down": {
        "en": "My trusted source is not answering right now. Please try again in a few minutes, or ask a doctor or pharmacist.",
        "ur": "میرا مستند ذریعہ ابھی جواب نہیں دے رہا۔ چند منٹ بعد دوبارہ کوشش کریں، یا ڈاکٹر یا فارماسسٹ سے پوچھیں۔",
        "hi": "मेरा भरोसेमंद स्रोत अभी जवाब नहीं दे रहा है। कुछ मिनट बाद फिर कोशिश करें, या डॉक्टर या फार्मासिस्ट से पूछें।",
        "roman_ur": "Mera mustanad zariya abhi jawab nahi de raha. Chand minute baad dobara koshish karein, ya doctor ya pharmacist se poochein."},
    "interaction_found": {
        "en": "Caution: the official label of {label} has a warning about {other} or its medicine group. It says: \"{text}\" Ask your doctor or pharmacist before you take them together.",
        "ur": "احتیاط: {label} کے سرکاری لیبل میں {other} یا اس کی قسم کی دواؤں کا ذکر ہے: \"{text}\" دونوں کو ساتھ لینے سے پہلے ڈاکٹر یا فارماسسٹ سے پوچھیں۔",
        "hi": "सावधानी: {label} के आधिकारिक लेबल में {other} या उसके समूह की दवाओं का ज़िक्र है: \"{text}\" दोनों को साथ लेने से पहले डॉक्टर या फार्मासिस्ट से पूछें।",
        "roman_ur": "Ehtiyat: {label} ke official label mein {other} ya us ki qisam ki dawaon ka zikr hai: \"{text}\" Dono ko sath lene se pehle doctor ya pharmacist se poochein."},
    "interaction_none": {
        "en": "I checked the official labels and did not find {a} and {b} mentioned together. That does not prove they are safe together, so please ask your doctor or pharmacist first.",
        "ur": "میں نے سرکاری لیبل دیکھے اور {a} اور {b} کا ایک ساتھ ذکر نہیں ملا۔ اس کا مطلب یہ نہیں کہ دونوں ساتھ محفوظ ہیں، اس لیے پہلے ڈاکٹر یا فارماسسٹ سے پوچھیں۔",
        "hi": "मैंने आधिकारिक लेबल देखे और {a} और {b} का एक साथ ज़िक्र नहीं मिला। इसका मतलब यह नहीं कि दोनों साथ में सुरक्षित हैं, इसलिए पहले डॉक्टर या फार्मासिस्ट से पूछें।",
        "roman_ur": "Maine official label dekhe aur {a} aur {b} ka ek sath zikr nahi mila. Is ka matlab yeh nahi ke dono sath mehfooz hain, is liye pehle doctor ya pharmacist se poochein."},
    "food_unknown": {
        "en": "I could not find reliable nutrition data for that food right now. Please check the food label or ask a healthcare professional.",
        "ur": "مجھے ابھی اس غذا کی قابل اعتماد غذائی معلومات نہیں ملیں۔ پیکٹ کا لیبل دیکھیں یا ماہر سے پوچھیں۔",
        "hi": "मुझे अभी इस खाने की विश्वसनीय पोषण जानकारी नहीं मिली। पैकेट का लेबल देखें या विशेषज्ञ से पूछें।",
        "roman_ur": "Mujhe abhi is ghiza ki qabil e aitmad maloomat nahi milin. Packet ka label dekhein ya mahir se poochein."},
    "food_note": {
        "en": "This is general food information, not a personal diet plan.", "ur": "یہ عام غذائی معلومات ہیں، ذاتی ڈائٹ پلان نہیں۔",
        "hi": "यह सामान्य पोषण जानकारी है, व्यक्तिगत डाइट प्लान नहीं।", "roman_ur": "Yeh aam ghizai maloomat hain, zaati diet plan nahi."},
    "papers_found": {
        "en": "Recent research found: {items} Open the source link to read the full study.", "ur": "یہ تحقیق ملی: {items} مکمل تحقیق کے لیے حوالہ کھولیں۔",
        "hi": "यह शोध मिला: {items} पूरा शोध पढ़ने के लिए स्रोत खोलें।", "roman_ur": "Yeh research mili: {items} Poori study ke liye source link kholein."},
    "papers_none": {
        "en": "I could not find research papers that match that topic in PubMed. Please try different words for the condition or topic.",
        "ur": "مجھے PubMed میں اس موضوع پر تحقیق نہیں ملی۔ دوسرے الفاظ استعمال کر کے دیکھیں۔",
        "hi": "मुझे PubMed में इस विषय पर शोध नहीं मिला। दूसरे शब्दों से कोशिश करें।",
        "roman_ur": "Mujhe PubMed mein is mauzu par research nahi mili. Doosre alfaz se koshish karein."},
    "need_location": {
        "en": "I can find a nearby {kind} for you. Please allow location, or type your city name.",
        "ur": "میں آپ کے لیے قریبی {kind} تلاش کر سکتا ہوں۔ لوکیشن کی اجازت دیں، یا اپنے شہر کا نام لکھیں۔",
        "hi": "मैं आपके लिए पास का {kind} ढूंढ सकता हूं। लोकेशन की अनुमति दें, या अपने शहर का नाम लिखें।",
        "roman_ur": "Main aap ke liye qareebi {kind} talash kar sakta hoon. Location ki ijazat dein, ya apne shehar ka naam likhein."},
    "places_found": {
        "en": "I found {count} nearby {kind} result(s) from {source}. The closest is {name}, about {km} km away.{far} Please call before going to confirm opening hours.",
        "ur": "{source} سے {count} قریبی {kind} ملے۔ سب سے قریب {name} ہے، تقریباً {km} کلومیٹر دور۔{far} جانے سے پہلے کال کر کے اوقات معلوم کر لیں۔",
        "hi": "{source} से {count} पास के {kind} मिले। सबसे पास {name} है, लगभग {km} किलोमीटर दूर।{far} जाने से पहले कॉल करके समय पूछ लें।",
        "roman_ur": "{source} se {count} qareebi {kind} mile. Sab se qareeb {name} hai, taqreeban {km} km door.{far} Jane se pehle call kar ke timing maloom kar lein."},
    "places_far": {"en": " That is quite far, so please check the map before going.", "ur": " یہ کافی دور ہے، پہلے نقشہ دیکھ لیں۔",
                   "hi": " यह काफी दूर है, पहले नक्शा देख लें।", "roman_ur": " Yeh kafi door hai, pehle map dekh lein."},
    "places_none": {
        "en": "I could not find a {kind} near that location on the map.", "ur": "نقشے پر اس جگہ کے قریب {kind} نہیں ملا۔",
        "hi": "नक्शे पर उस जगह के पास {kind} नहीं मिला।", "roman_ur": "Map par us jagah ke qareeb {kind} nahi mila."},
    "city_unknown": {
        "en": "I could not find the place \"{city}\". Please check the spelling.", "ur": "مجھے \"{city}\" نہیں ملا۔ ہجے دیکھ لیں۔",
        "hi": "मुझे \"{city}\" नहीं मिला। वर्तनी जांच लें।", "roman_ur": "Mujhe \"{city}\" nahi mila. Spelling dekh lein."},
    "places_down": {
        "en": "Location search is unavailable right now. Please try again in a few minutes.", "ur": "مقام کی تلاش ابھی دستیاب نہیں۔ چند منٹ بعد کوشش کریں۔",
        "hi": "लोकेशन खोज अभी उपलब्ध नहीं है। कुछ मिनट बाद कोशिश करें।", "roman_ur": "Location search abhi dastyab nahi. Chand minute baad koshish karein."},
    "doctors_found": {
        "en": "Available verified doctors: {items} Use the WhatsApp or Call button to contact directly.",
        "ur": "دستیاب تصدیق شدہ ڈاکٹر: {items} رابطے کے لیے WhatsApp یا Call کا بٹن دبائیں۔",
        "hi": "उपलब्ध सत्यापित डॉक्टर: {items} संपर्क के लिए WhatsApp या Call बटन दबाएं।",
        "roman_ur": "Dastyab verified doctor: {items} Rabte ke liye WhatsApp ya Call ka button dabayein."},
    "doctors_no_specialty": {
        "en": "I do not have a verified {wanted} listed yet. Available specialty: {available}.",
        "ur": "ابھی میرے پاس تصدیق شدہ {wanted} نہیں ہے۔ دستیاب شعبہ: {available}۔",
        "hi": "अभी मेरे पास सत्यापित {wanted} नहीं है। उपलब्ध विशेषज्ञता: {available}।",
        "roman_ur": "Abhi mere paas verified {wanted} nahi hai. Dastyab specialty: {available}."},
    "doctors_no_city": {
        "en": "I do not have a verified doctor listed in {city} yet. You can ask me which doctors are available.",
        "ur": "ابھی {city} میں میرے پاس تصدیق شدہ ڈاکٹر نہیں ہے۔ آپ پوچھ سکتے ہیں کہ کون سے ڈاکٹر دستیاب ہیں۔",
        "hi": "अभी {city} में मेरे पास सत्यापित डॉक्टर नहीं है। आप पूछ सकते हैं कि कौन से डॉक्टर उपलब्ध हैं।",
        "roman_ur": "Abhi {city} mein mere paas verified doctor nahi hai. Aap pooch sakte hain ke kaun se doctor dastyab hain."},
    "which_specialist": {
        "en": "For this kind of problem people usually see a {wanted}. If you are not sure, a family doctor can examine you first and refer you.",
        "ur": "اس طرح کے مسئلے کے لیے عموماً {wanted} کو دکھایا جاتا ہے۔ یقین نہ ہو تو پہلے فیملی ڈاکٹر کو دکھائیں، وہ آگے بھیج سکتے ہیں۔",
        "hi": "इस तरह की समस्या के लिए आमतौर पर {wanted} को दिखाया जाता है। पक्का न हो तो पहले फैमिली डॉक्टर को दिखाएं, वे आगे भेज सकते हैं।",
        "roman_ur": "Is tarah ke maslay ke liye aam tor par {wanted} ko dikhaya jata hai. Yaqeen na ho to pehle family doctor ko dikhayein, wo aage bhej sakte hain."},
    "report_intro": {
        "en": "Here is how the values compare.", "ur": "آپ کی قدروں کا موازنہ یہ ہے۔", "hi": "आपके नंबरों की तुलना यह है।", "roman_ur": "Aap ki values ka muqabla yeh hai."},
    "report_note": {
        "en": "Ranges differ between laboratories, ages and sexes. This is not a diagnosis, so please show the report to your doctor.",
        "ur": "حدیں لیبارٹری، عمر اور جنس کے لحاظ سے مختلف ہوتی ہیں۔ یہ تشخیص نہیں ہے، رپورٹ اپنے ڈاکٹر کو دکھائیں۔",
        "hi": "सीमाएं लैब, उम्र और लिंग के अनुसार अलग होती हैं। यह निदान नहीं है, रिपोर्ट अपने डॉक्टर को दिखाएं।",
        "roman_ur": "Range lab, umar aur jins ke hisab se mukhtalif hoti hain. Yeh tashkhees nahi hai, report apne doctor ko dikhayein."},
    "urgent_value": {
        "en": "Important: {name} is far outside the usual range. Contact a doctor or emergency department now, especially if you feel unwell.",
        "ur": "اہم: {name} معمول کی حد سے بہت باہر ہے۔ ابھی ڈاکٹر یا ایمرجنسی سے رابطہ کریں، خاص طور پر اگر طبیعت خراب ہو۔",
        "hi": "ज़रूरी: {name} सामान्य सीमा से बहुत बाहर है। अभी डॉक्टर या इमरजेंसी से संपर्क करें, खासकर अगर तबीयत खराब हो।",
        "roman_ur": "Zaroori: {name} normal range se bohat bahar hai. Abhi doctor ya emergency se rabta karein, khaas tor par agar tabiyat kharab ho."},
    "saved": {"en": "Saved: {items}.", "ur": "محفوظ ہو گیا: {items}۔", "hi": "सेव हो गया: {items}।", "roman_ur": "Save ho gaya: {items}."},
    "saved_how": {
        "en": "Ask \"show my {name} history\" to see your readings.", "ur": "اپنی ریڈنگز دیکھنے کے لیے لکھیں: میری {name} ہسٹری دکھاؤ۔",
        "hi": "अपनी रीडिंग देखने के लिए लिखें: मेरी {name} हिस्ट्री दिखाओ।", "roman_ur": "Apni readings dekhne ke liye likhein: show my {name} history."},
    "history": {
        "en": "Your {name}: {count} reading(s). Latest {latest}, average {average}, lowest {lowest}, highest {highest}.",
        "ur": "آپ کا {name}: {count} ریڈنگ۔ تازہ ترین {latest}، اوسط {average}، کم ترین {lowest}، زیادہ ترین {highest}۔",
        "hi": "आपका {name}: {count} रीडिंग। ताज़ा {latest}, औसत {average}, सबसे कम {lowest}, सबसे ज़्यादा {highest}।",
        "roman_ur": "Aap ka {name}: {count} reading. Latest {latest}, average {average}, sab se kam {lowest}, sab se zyada {highest}."},
    "trend_rising": {"en": "Recent readings are higher than earlier ones.", "ur": "حالیہ ریڈنگز پہلے سے زیادہ ہیں۔", "hi": "हाल की रीडिंग पहले से ज़्यादा हैं।", "roman_ur": "Haal ki readings pehle se zyada hain."},
    "trend_falling": {"en": "Recent readings are lower than earlier ones.", "ur": "حالیہ ریڈنگز پہلے سے کم ہیں۔", "hi": "हाल की रीडिंग पहले से कम हैं।", "roman_ur": "Haal ki readings pehle se kam hain."},
    "trend_steady": {"en": "Your readings are steady.", "ur": "آپ کی ریڈنگز مستحکم ہیں۔", "hi": "आपकी रीडिंग स्थिर हैं।", "roman_ur": "Aap ki readings stable hain."},
    "history_empty": {
        "en": "You have no saved {name} readings yet. Write for example: save my BP 120/80, or save my sugar 110.",
        "ur": "ابھی آپ کی {name} کی کوئی ریڈنگ محفوظ نہیں۔ مثلاً لکھیں: save my BP 120/80",
        "hi": "अभी आपकी {name} की कोई रीडिंग सेव नहीं है। जैसे लिखें: save my BP 120/80",
        "roman_ur": "Abhi aap ki {name} ki koi reading save nahi hai. Misal ke taur par likhein: save my BP 120/80"},
    "reading_note": {
        "en": "These are general adult ranges, not a diagnosis.", "ur": "یہ بالغوں کی عام حدیں ہیں، تشخیص نہیں۔",
        "hi": "ये वयस्कों की सामान्य सीमाएं हैं, निदान नहीं।", "roman_ur": "Yeh baligh afraad ki aam range hain, tashkhees nahi."},
    "bmi": {
        "en": "Your BMI is {bmi}, which is in the {category} range. For your height, a healthy weight is about {low} to {high} kg. BMI is a general guide for adults; for South Asian people health risks can start from 23.",
        "ur": "آپ کا BMI {bmi} ہے، جو {category} کی حد میں ہے۔ آپ کے قد کے لیے صحت مند وزن تقریباً {low} سے {high} کلو ہے۔ جنوبی ایشیائی افراد میں خطرہ 23 سے شروع ہو سکتا ہے۔",
        "hi": "आपका BMI {bmi} है, जो {category} की सीमा में है। आपकी लंबाई के लिए स्वस्थ वजन लगभग {low} से {high} किलो है। दक्षिण एशियाई लोगों में जोखिम 23 से शुरू हो सकता है।",
        "roman_ur": "Aap ka BMI {bmi} hai, jo {category} range mein hai. Aap ke qad ke liye sehatmand wazan taqreeban {low} se {high} kg hai. South Asian logon mein risk 23 se shuru ho sakta hai."},
    "bmi_need": {
        "en": "I can work out your BMI. Please write your weight and height together, for example: BMI 70 kg 170 cm.",
        "ur": "میں آپ کا BMI نکال سکتا ہوں۔ وزن اور قد ساتھ لکھیں، مثلاً: BMI 70 kg 170 cm",
        "hi": "मैं आपका BMI निकाल सकता हूं। वजन और लंबाई साथ लिखें, जैसे: BMI 70 kg 170 cm",
        "roman_ur": "Main aap ka BMI nikal sakta hoon. Wazan aur qad sath likhein, misal: BMI 70 kg 170 cm"},
}

_WORDS: dict[str, dict[str, str]] = {
    "typical": {"en": "within the usual range", "ur": "معمول کی حد میں", "hi": "सामान्य सीमा में", "roman_ur": "normal range mein"},
    "recorded": {"en": "", "ur": "", "hi": "", "roman_ur": ""},
    "low": {"en": "below the usual range", "ur": "معمول سے کم", "hi": "सामान्य से कम", "roman_ur": "normal se kam"},
    "raised": {"en": "slightly above the usual range", "ur": "معمول سے تھوڑا زیادہ", "hi": "सामान्य से थोड़ा ज़्यादा", "roman_ur": "normal se thora zyada"},
    "high": {"en": "above the usual range", "ur": "معمول سے زیادہ", "hi": "सामान्य से ज़्यादा", "roman_ur": "normal se zyada"},
    "urgent_low": {"en": "far below the usual range", "ur": "معمول سے بہت کم", "hi": "सामान्य से बहुत कम", "roman_ur": "normal se bohat kam"},
    "urgent_high": {"en": "far above the usual range", "ur": "معمول سے بہت زیادہ", "hi": "सामान्य से बहुत ज़्यादा", "roman_ur": "normal se bohat zyada"},
    "pharmacy": {"en": "pharmacy", "ur": "فارمیسی", "hi": "फार्मेसी", "roman_ur": "pharmacy"},
    "hospital": {"en": "hospital", "ur": "ہسپتال", "hi": "अस्पताल", "roman_ur": "hospital"},
    "clinic": {"en": "clinic", "ur": "کلینک", "hi": "क्लिनिक", "roman_ur": "clinic"},
    "underweight": {"en": "underweight", "ur": "کم وزن", "hi": "कम वजन", "roman_ur": "kam wazan"},
    "healthy": {"en": "healthy", "ur": "صحت مند", "hi": "स्वस्थ", "roman_ur": "sehatmand"},
    "overweight": {"en": "overweight", "ur": "زیادہ وزن", "hi": "ज़्यादा वजन", "roman_ur": "zyada wazan"},
    "obesity": {"en": "obesity", "ur": "موٹاپا", "hi": "मोटापा", "roman_ur": "motapa"},
}


def say(key: str, language: str = "en", **values) -> str:
    entry = _M[key]
    return entry.get(language, entry["en"]).format(**values)


def word(key: str, language: str = "en") -> str:
    entry = _WORDS[key]
    return entry.get(language, entry["en"])
