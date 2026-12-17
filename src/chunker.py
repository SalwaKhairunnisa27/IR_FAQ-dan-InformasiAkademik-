import json
import os
import re

try:
    from src.config import CHUNK_B_OVERLAP, CHUNK_B_SIZE, PASSAGES_DIR
except ImportError:
    from config import CHUNK_B_OVERLAP, CHUNK_B_SIZE, PASSAGES_DIR


APPENDIX_RE = re.compile(
    r"(?im)(^\s*lampiran\s+\d+|^\s*daftar\s+isi\b|^\s*daftar\s+tabel\b|"
    r"^\s*daftar\s+gambar\b|^\s*daftar\s+lampiran\b|^\s*kata\s+pengantar\b|"
    r"^\s*sambutan\s+(?:dekan|rektor)\b|^\s*prakata\b|"
    r"^\s*halaman\s+pengesahan\b|^\s*tim\s+penyusun\b|"
    r"lembar\s+persetujuan\s+dosen\s+pembimbing|format\s+sampul|"
    r"contoh\s+halaman\s+judul|^\s*glosarium\b)"
)

PASCA_RE = re.compile(r"\b(magister|doktor|pascasarjana|s2|s3|tesis|disertasi)\b", re.IGNORECASE)
SARJANA_RE = re.compile(r"\b(sarjana|s1|d3|d4|sarjana terapan|skripsi)\b", re.IGNORECASE)


def clean_chunk_text(text):
    # Hapus artefak karakter bagan dari hasil konversi OCR PKL
    text = re.sub(r"[田租]+", "", text)
    # Rapikan spasi ganda yang muncul setelah penghapusan karakter
    text = re.sub(r"\s{2,}", " ", text)
    return text.strip()


def detect_pasal(text, current_pasal):
    match = re.search(r"(Pasal\s+\d+|BAB\s+[IVX]+)", text, re.IGNORECASE)
    if match:
        return match.group(0).title()
    return current_pasal


def detect_is_appendix(doc_id, text):
    if doc_id == "kalender_akademik_2025_2026":
        return False
    if APPENDIX_RE.search(text):
        return True
    # Halaman daftar isi biasanya penuh titik-titik beruntun (hindari false-positive tabel contoh penulisan)
    if (text.count("....") >= 6 or text.count(". . .") >= 4) and "Penulisan Pustaka" not in text:
        return True
    return False


def detect_jenjang(doc_id, text):
    if doc_id == "panduan_skripsi_2023":
        return "sarjana"
    has_pasca = bool(PASCA_RE.search(text))
    has_sarjana = bool(SARJANA_RE.search(text))
    if has_pasca and not has_sarjana:
        return "pascasarjana"
    if has_sarjana and not has_pasca:
        return "sarjana"
    return "umum"


def chunk_strategy_a(pages):
    passages = []
    current_pasal = "-"
    last_doc_id = None
    for page_data in pages:
        doc_id = page_data["doc_id"]
        if doc_id != last_doc_id:
            current_pasal = "-"
            last_doc_id = doc_id

        text = clean_chunk_text(page_data["text"])
        if len(text) < 30:
            continue
        raw_blocks = re.split(r"\n\n+|(?=\bPasal\s+\d+\b)", page_data["text"])
        buffer = ""
        idx = 1
        for block in raw_blocks:
            block = clean_chunk_text(block)
            if not block:
                continue
            current_pasal = detect_pasal(block, current_pasal)
            if len((buffer + " " + block).split()) < 30:
                buffer = (buffer + " " + block).strip()
                continue
            final_text = clean_chunk_text((buffer + " " + block) if buffer else block)
            buffer = ""
            passages.append({
                "passage_id": f"A_{doc_id}_p{page_data['page']}_{idx:02d}",
                "strategy": "A",
                "doc_id": doc_id,
                "doc_title": page_data["doc_title"],
                "page": page_data["page"],
                "pasal": current_pasal,
                "is_appendix": detect_is_appendix(doc_id, final_text),
                "jenjang": detect_jenjang(doc_id, final_text),
                "word_count": len(final_text.split()),
                "raw_text": final_text,
            })
            idx += 1
        if buffer and len(buffer.split()) >= 10:
            final_buffer = clean_chunk_text(buffer)
            passages.append({
                "passage_id": f"A_{doc_id}_p{page_data['page']}_{idx:02d}",
                "strategy": "A",
                "doc_id": doc_id,
                "doc_title": page_data["doc_title"],
                "page": page_data["page"],
                "pasal": current_pasal,
                "is_appendix": detect_is_appendix(doc_id, final_buffer),
                "jenjang": detect_jenjang(doc_id, final_buffer),
                "word_count": len(final_buffer.split()),
                "raw_text": final_buffer,
            })
    return passages


def chunk_strategy_b(pages):
    passages = []
    current_pasal = "-"
    last_doc_id = None
    step = CHUNK_B_SIZE - CHUNK_B_OVERLAP
    for page_data in pages:
        doc_id = page_data["doc_id"]
        if doc_id != last_doc_id:
            current_pasal = "-"
            last_doc_id = doc_id

        text = clean_chunk_text(page_data["text"])
        words = text.split()
        if len(words) < 20:
            continue
        current_pasal = detect_pasal(text, current_pasal)
        idx = 1
        for start in range(0, len(words), step):
            chunk_words = words[start : start + CHUNK_B_SIZE]
            if len(chunk_words) < 20 and idx > 1:
                break
            chunk_text = " ".join(chunk_words)
            current_pasal = detect_pasal(chunk_text, current_pasal)
            passages.append({
                "passage_id": f"B_{doc_id}_p{page_data['page']}_{idx:02d}",
                "strategy": "B",
                "doc_id": doc_id,
                "doc_title": page_data["doc_title"],
                "page": page_data["page"],
                "pasal": current_pasal,
                "is_appendix": detect_is_appendix(doc_id, chunk_text),
                "jenjang": detect_jenjang(doc_id, chunk_text),
                "word_count": len(chunk_words),
                "raw_text": chunk_text,
            })
            idx += 1
            if start + CHUNK_B_SIZE >= len(words):
                break
    return passages


def run_chunking():
    pages_path = os.path.join(PASSAGES_DIR, "pages.jsonl")
    with open(pages_path, "r", encoding="utf-8") as f:
        pages = [json.loads(line) for line in f if line.strip()]

    passages_a = chunk_strategy_a(pages)
    passages_b = chunk_strategy_b(pages)

    with open(os.path.join(PASSAGES_DIR, "passages_A.jsonl"), "w", encoding="utf-8") as fa:
        for p in passages_a:
            fa.write(json.dumps(p, ensure_ascii=False) + "\n")

    with open(os.path.join(PASSAGES_DIR, "passages_B.jsonl"), "w", encoding="utf-8") as fb:
        for p in passages_b:
            fb.write(json.dumps(p, ensure_ascii=False) + "\n")

    avg_a = sum(p["word_count"] for p in passages_a) / len(passages_a)
    avg_b = sum(p["word_count"] for p in passages_b) / len(passages_b)

    print("=== STATISTIK CHUNKING ===")
    print(f"Ukuran A: {len(passages_a)} passage | Rata-rata panjang: {avg_a:.1f} kata")
    print(f"Ukuran B: {len(passages_b)} passage | Rata-rata panjang: {avg_b:.1f} kata")


if __name__ == "__main__":
    run_chunking()
