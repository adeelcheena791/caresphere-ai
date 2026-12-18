"""Seed SYNTHETIC demo documents for RAG testing. Clearly labelled, not real medical guidance."""
from sqlalchemy import select
from .database import SessionLocal
from .library import add_document
from .migrate import upgrade_database
from .models import Document, MedicalSource

DOCS = [
    ("Synthetic Demo: Diabetes Basics (EN)", "en",
     "Diabetes is a condition where blood sugar stays higher than normal. Common signs can include "
     "increased thirst, frequent urination, tiredness and slow healing. A blood test such as HbA1c is "
     "used by clinicians to check long-term sugar control. Regular meals, physical activity and "
     "clinician-guided treatment help many people manage diabetes. This synthetic demo text is not medical advice."),
    ("Synthetic Demo: Sugar / Diabetes (Roman Urdu)", "roman_ur",
     "Sugar ki bimari mein khoon mein sugar zyada ho jati hai. Zyada pyaas lagna, bar bar peshab ana aur "
     "kamzori aam alamat ho sakti hain. Doctor HbA1c test se sugar control check karta hai. "
     "Ye synthetic demo text hai, ye tibbi mashwara nahi hai."),
    ("Synthetic Demo: ذیابیطس کی بنیادی معلومات (Urdu)", "ur",
     "ذیابیطس میں خون میں شکر کی مقدار معمول سے زیادہ ہو جاتی ہے۔ زیادہ پیاس، بار بار پیشاب اور تھکاوٹ "
     "عام علامات ہو سکتی ہیں۔ ڈاکٹر HbA1c ٹیسٹ سے شکر کا کنٹرول جانچتا ہے۔ یہ مصنوعی نمونہ متن ہے، طبی مشورہ نہیں ہے۔"),
    ("Synthetic Demo: मधुमेह की मूल जानकारी (Hindi)", "hi",
     "मधुमेह में रक्त में शर्करा सामान्य से अधिक हो जाती है। अधिक प्यास, बार बार पेशाब और थकान "
     "सामान्य लक्षण हो सकते हैं। डॉक्टर HbA1c परीक्षण से शर्करा नियंत्रण जांचता है। यह कृत्रिम नमूना पाठ है, चिकित्सा सलाह नहीं है।"),
    ("Synthetic Demo: Dengue Warning Signs (EN)", "en",
     "Dengue is spread by mosquito bites and often starts with high fever, headache and body pain. "
     "Warning signs that need urgent care include severe stomach pain, repeated vomiting, bleeding "
     "gums and extreme tiredness. Drinking fluids and clinician assessment are important. "
     "This synthetic demo text is not medical advice."),
    ("Synthetic Demo: Bukhaar aur Dengue (Roman Urdu)", "roman_ur",
     "Dengue machhar ke kaatne se hota hai aur tez bukhaar, sar dard aur jism dard se shuru ho sakta hai. "
     "Pet mein shadeed dard, bar bar ulti aur masoodon se khoon ana khatre ki alamat hain, foran doctor ko dikhayen. "
     "Ye synthetic demo text hai, ye tibbi mashwara nahi hai."),
]

def seed_rag():
    upgrade_database()
    with SessionLocal() as db:
        source = db.scalar(select(MedicalSource).where(MedicalSource.name == "CareSphere Synthetic Demo Corpus"))
        if not source:
            source = MedicalSource(name="CareSphere Synthetic Demo Corpus", publisher="CareSphere (synthetic)",
                                   licence_name="Synthetic demo - internal", approval_status="approved")
            db.add(source); db.flush()
        added = 0
        for title, lang, text in DOCS:
            if db.scalar(select(Document).where(Document.title == title)):
                continue
            add_document(db, source.id, title, text, lang, synthetic=True)
            added += 1
        db.commit()
    print(f"Seeded synthetic RAG corpus: {added} new documents (EN/Urdu/Roman Urdu/Hindi). Synthetic demo only.")

if __name__ == "__main__":
    seed_rag()
