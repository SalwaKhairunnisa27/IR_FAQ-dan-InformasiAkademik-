"""Lapisan percakapan ringan untuk tab Tanya Jawab.

Tidak memakai API AI: sapaan, ucapan terima kasih, dan pertanyaan di luar topik
ditangani sebelum pencarian, supaya chatbot tidak menjawab dengan pesan error.
"""
import re

GREETING_RE = re.compile(
    r"^(?:hai+|halo+|hi+|hey+|salam|assalamu.?alaikum(?:\s+walaikum)?|"
    r"selamat\s+(?:pagi|siang|sore|malam))\b[\s.!?]*$",
    re.IGNORECASE,
)
THANKS_RE = re.compile(
    r"^(?:terima\s+kasih|makasih|mksh|thanks|thx|terimakasih)\b[\s.!?]*$",
    re.IGNORECASE,
)
IDENTITY_RE = re.compile(
    r"^(?:siapa\s+(?:kamu|anda)|kamu\s+siapa|nama\s+kamu|apa\s+kamu|"
    r"(?:bisa|dapat)\s+(?:apa|kamu|anda)|apa\s+yang\s+bisa\s+kamu)",
    re.IGNORECASE,
)
HELP_RE = re.compile(
    r"^(?:help|bantuan|tolong| mau\s+bertanya|ada\s+yang\s+bisa\s+ditanyakan)",
    re.IGNORECASE,
)
OUT_OF_SCOPE_RE = re.compile(
    r"\b(cuaca|harga\s+saham|olahraga|resep|lagu|film|berita\s+terkini|jam\s+berapa)\b",
    re.IGNORECASE,
)

DEFAULT_SUGGESTIONS = [
    "Apa syarat skripsi di UNJ?",
    "Bagaimana prosedur pengajuan cuti akademik?",
    "Kapan batas akhir pembayaran UKT?",
    "Apa saja persyaratan mengikuti yudisium?",
]


def small_talk_reply(text: str) -> str | None:
    """Balasan percakapan ringan. None berarti lanjut ke pencarian dokumen."""
    raw = (text or "").strip()
    if not raw:
        return None
    low = raw.lower()

    if GREETING_RE.match(low):
        return (
            "Halo! 👋 Saya asisten pencarian akademik UNJ. "
            "Saya bisa membantu cari aturan cuti, KRS, skripsi, tugas akhir, PKL, "
            "yudisium, UKT, dan kalender akademik dari 8 dokumen resmi UNJ.\n\n"
            "Silakan ketik pertanyaan Anda, atau coba contoh di bawah."
        )
    if THANKS_RE.match(low):
        return "Sama-sama! Senang bisa membantu. Ada lagi yang ingin dicari?"
    if IDENTITY_RE.match(low):
        return (
            "Saya asisten Tanya Jawab akademik UNJ — bukan asisten umum. "
            "Jawaban saya diambil langsung dari dokumen resmi UNJ yang telah diindeks, "
            "lengkap dengan nama dokumen dan nomor halamannya."
        )
    if HELP_RE.match(low):
        return (
            "Tulis pertanyaan Anda dengan kata kunci yang jelas, misalnya "
            "\"apa syarat yudisium?\" atau \"kapan batas UKT?\". "
            "Saya akan carikan passage terkait lalu merangkum jawabannya."
        )
    if OUT_OF_SCOPE_RE.search(low):
        return (
            "Maaf, saya hanya menjawab hal yang ada di dokumen akademik UNJ "
            "(cuti, KRS, skripsi, tugas akhir, PKL, yudisium, UKT, kalender akademik). "
            "Coba tanyakan salah satu topik itu ya."
        )
    return None


def no_result_reply(text: str, suggestions: list[str] | None = None) -> tuple[str, list[str]]:
    """Balasan saat pencarian tidak menemukan passage (negative error / false negative)."""
    suggestions = list(suggestions or DEFAULT_SUGGESTIONS)[:4]
    parts = [
        "Belum ada bagian dokumen yang cocok untuk pertanyaan itu. Saya hanya menjawab "
        "dari 8 dokumen resmi UNJ, jadi kadang kata kuncinya perlu diganti.",
        "",
        "Coba salah satu pertanyaan ini:",
    ]
    parts += [f"- {q}" for q in suggestions]
    return "\n".join(parts), suggestions
