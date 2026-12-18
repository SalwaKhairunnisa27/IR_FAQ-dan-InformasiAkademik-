import json
import re
from pathlib import Path
from Sastrawi.Stemmer.StemmerFactory import StemmerFactory

BASE_DIR = Path(__file__).resolve().parent.parent
CACHE_PATH = BASE_DIR / "data" / "index" / "stem_cache.json"

PROTECTED_WORDS = {
    "tidak",
    "bukan",
    "minimal",
    "maksimal",
    "wajib",
    "kecuali",
}

# Ejaan alternatif/typo yang dipakai dosen di kuesioner & laporan.
# Diterapkan ke query maupun dokumen agar tokenisasi tetap konsisten.
TYPO_MAP = {
    "waisuda": "wisuda",
    "udisium": "yudisium",
    "haruss": "harus",
    "skirpsi": "skripsi",
    "skrispi": "skripsi",
    "skripsii": "skripsi",
    "skrpsi": "skripsi",
    "skripis": "skripsi",
}

STOPWORDS = {
    "yang", "dan", "di", "ke", "dari", "pada", "untuk", "dengan", "atau",
    "adalah", "ialah", "yaitu", "ini", "itu", "tersebut", "dalam", "atas",
    "oleh", "sebagai", "bagi", "akan", "telah", "sudah", "sedang", "dapat",
    "bisa", "harus", "perlu", "juga", "serta", "pun", "lah", "kah", "tah",
    "nya", "ku", "mu", "saya", "aku", "kamu", "anda", "kita", "kami", "mereka",
    "ia", "dia", "bahwa", "agar", "supaya", "jika", "bila", "kalau", "ketika",
    "saat", "sebelum", "sesudah", "setelah", "antara", "sekitar", "secara",
    "para", "tiap", "setiap", "semua", "seluruh", "suatu", "satu", "dua",
    "tiga", "empat", "lima", "enam", "tujuh", "delapan", "sembilan", "sepuluh",
    "berapa", "bagaimana", "mengapa", "kenapa", "apa", "siapa", "mana", "kapan",
    "halo", "min", "kak", "mohon", "yth", "terima", "kasih", "tolong", "dong",
    "deh", "sih", "ya", "yuk", "gan", "bro", "apaan", "apasih", "apasi",
    "nih", "tuh", "emang", "gitu", "kayak", "maksud", "maksudnya", "arti",
    "artinya", "jelasin", "jelaskan", "pengertian", "definisi",
} - PROTECTED_WORDS

_STEMMER = None
_STEM_CACHE: dict[str, str] = {}
_CACHE_LOADED = False


def _load_cache() -> None:
    global _STEM_CACHE, _CACHE_LOADED
    if _CACHE_LOADED:
        return
    if CACHE_PATH.exists():
        try:
            with CACHE_PATH.open("r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict):
                    _STEM_CACHE = {str(k): str(v) for k, v in data.items()}
        except Exception:
            _STEM_CACHE = {}
    _CACHE_LOADED = True


def save_stem_cache() -> None:
    CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
    with CACHE_PATH.open("w", encoding="utf-8") as f:
        json.dump(_STEM_CACHE, f, ensure_ascii=False)


def _get_stemmer():
    global _STEMMER
    if _STEMMER is None:
        factory = StemmerFactory()
        _STEMMER = factory.create_stemmer()
    return _STEMMER


def stem_cached(word: str) -> str:
    _load_cache()
    if word not in _STEM_CACHE:
        _STEM_CACHE[word] = _get_stemmer().stem(word)
    return _STEM_CACHE[word]


def normalize_text(text: str) -> str:
    if not text:
        return ""
    text = text.lower()
    # Seragamkan ejaan kuesioner dosen ke ejaan resmi dokumen.
    for wrong, right in TYPO_MAP.items():
        text = re.sub(rf"\b{re.escape(wrong)}\b", right, text)
    text = re.sub(r"[^a-z0-9.\-\s]", " ", text)
    text = re.sub(r"(?<!\d)\.(?!\d)", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def tokenize_text(text: str) -> list[str]:
    if not text:
        return []
    return text.split()


def remove_stopwords(tokens: list[str]) -> list[str]:
    result = []
    for tok in tokens:
        clean_tok = tok.strip("-")
        if not clean_tok:
            continue
        if clean_tok in PROTECTED_WORDS or clean_tok not in STOPWORDS:
            result.append(clean_tok)
    return result


def preprocess_text(text: str) -> list[str]:
    normalized = normalize_text(text)
    tokens = tokenize_text(normalized)
    filtered = remove_stopwords(tokens)

    stemmed_tokens: list[str] = []
    for tok in filtered:
        if re.fullmatch(r"\d+(?:\.\d+)?", tok):
            stemmed_tokens.append(tok)
        else:
            stemmed_tokens.append(stem_cached(tok))

    return [t for t in stemmed_tokens if t]


if __name__ == "__main__":
    sample = (
        "Mahasiswa wajib mengajukan cuti akademik minimal 1 semester "
        "dengan IPK tidak kurang dari 2.00 dan maksimal 24 SKS."
    )
    print("Asli  :", sample)
    print("Hasil :", preprocess_text(sample))
    save_stem_cache()