"""Normalisation for English, Modern Standard Arabic and Egyptian Arabizi queries."""
import re

ARABIC_DIACRITICS = re.compile(r"[\u0617-\u061A\u064B-\u0652\u0670\u06D6-\u06ED]")
TATWEEL = "\u0640"

# A small Arabizi bridge. It is not a full transliteration system: it maps the words that actually
# show up in support questions, which is enough for retrieval and is tested in tests/test_chatbot.py.
ARABIZI = {
    "3ayez": "عايز", "3ayza": "عايزة", "3awez": "عايز", "3awza": "عايزة",
    "kam": "كام", "kda": "كده", "eh": "ايه", "eih": "ايه", "ezay": "ازاي",
    "2bl": "قبل", "abl": "قبل", "b3d": "بعد", "ba3d": "بعد",
    "mish": "مش", "msh": "مش", "mesh": "مش", "mafish": "مفيش",
    "3andoko": "عندكم", "3andkom": "عندكم", "andoko": "عندكم",
    "arg3": "ارجع", "arga3": "ارجع", "astbdal": "استبدال", "estbdal": "استبدال",
    "shahn": "شحن", "shipping": "شحن", "floos": "فلوس", "felos": "فلوس",
    "taghyeer": "تغيير", "ta7weel": "تحويل", "7awaleen": "حوالين",
    "ma2as": "مقاس", "ma2asat": "مقاسات", "mogass": "مقاس",
    "talab": "طلب", "talaby": "طلبي", "order": "طلب",
    "youm": "يوم", "yom": "يوم", "ayam": "ايام", "sa3a": "ساعه", "geneh": "جنيه", "gnih": "جنيه",
    "tawseel": "توصيل", "tawsel": "توصيل", "istibdal": "استبدال", "wein": "فين", "fen": "فين",
    "7aga": "حاجه", "7agat": "حاجات", "masareef": "مصاريف", "msaref": "مصاريف",
    "law": "لو",
}

STOPWORDS = {
    "the", "a", "an", "is", "are", "do", "does", "did", "can", "i", "you", "we", "my", "your", "to", "of",
    "and", "or", "for", "in", "on", "at", "it", "this", "that", "how", "what", "when", "where", "if", "with",
    "من", "في", "على", "عن", "الى", "إلى", "لو", "هل", "ايه", "إيه", "ازاي", "إزاي", "امتى", "إمتى",
    "انا", "أنا", "هو", "هي", "ده", "دي", "اللي", "بس", "مع", "كان",
}


def normalise_arabic(text: str) -> str:
    text = ARABIC_DIACRITICS.sub("", text)
    text = text.replace(TATWEEL, "")
    for a, b in (("أ", "ا"), ("إ", "ا"), ("آ", "ا"), ("ى", "ي"), ("ة", "ه"), ("ؤ", "و"), ("ئ", "ي")):
        text = text.replace(a, b)
    return text


def tokens(text: str):
    text = normalise_arabic(text.lower())
    out = []
    for raw in re.findall(r"[a-z0-9\u0600-\u06FF]+", text):
        word = ARABIZI.get(raw, raw)
        word = normalise_arabic(word)
        if word in STOPWORDS or len(word) < 2:
            continue
        out.append(word)
    return out


def is_arabic(text: str) -> bool:
    arabic = len(re.findall(r"[\u0600-\u06FF]", text))
    latin = len(re.findall(r"[A-Za-z]", text))
    return arabic > latin
