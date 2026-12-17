import json
import os
import re
import sys

import pymupdf

try:
    from src.config import DOCUMENTS, OCR_OVERRIDES_DIR, PASSAGES_DIR, resolve_pdf_path
except ImportError:
    from config import DOCUMENTS, OCR_OVERRIDES_DIR, PASSAGES_DIR, resolve_pdf_path


def clean_text(text):
    # 1. Hapus artefak karakter bagan dari hasil konversi OCR PKL
    text = re.sub(r"[田租]+", "", text)

    # 2. Hapus header/footer berulang khas dokumen UNJ (case-insensitive)
    header_footer_patterns = [
        r"(?im)^\s*universitas negeri ja[k]?arta\s*$",
        r"(?im)^\s*buku saku akademik dan kemahasiswaan(\s+\d{4}/\d{4})?\s*$",
        r"(?im)^\s*buku pedoman akademik(\s+fakultas teknik)?(\s+unj)?(\s+\d{4})?\s*$",
        r"(?im)^\s*buku panduan skripsi(\s+sarjana)?(\s+ft)?(\s+unj)?(\s+\d{4})?\s*$",
        r"(?im)^\s*buku pedoman tugas akhir(\s+unj)?(\s+\d{4})?\s*$",
        r"(?im)^\s*pedoman praktik kerja lapangan(\s+\(pkl\))?(\s+\d{4})?\s*$",
        r"(?im)^\s*pedoman pkl(\s+\d{4})?\s*$",
        r"(?im)^\s*petunjuk teknis magang/praktik kerja lapangan.*$",
        r"(?im)^\s*(halaman|hal\.?|page)\s*\d+(\s*dari\s*\d+)?\s*$",
        r"(?im)^\s*[-–—]?\s*\d+\s*[-–—]?\s*$",        # Nomor halaman angka Arab berdiri sendiri
        r"(?im)^\s*[-–—]?\s*[ivxlcdm]+\s*[-–—]?\s*$",  # Nomor halaman angka Romawi berdiri sendiri
    ]
    for pattern in header_footer_patterns:
        text = re.sub(pattern, "", text)

    # 3. Hapus header tabel SOP PKL yang berulang di tiap halaman
    sop_header_re = (
        r"(?is)No\.\s*Kegiatan\s*Pelaksana\s*Mutu Baku\s*Keterangan\s*"
        r"Mahasiswa\s*Koordinator\s*PKL/Magang\s*Dosen\s*Pembimbing\s*"
        r"Industri\s*Dosen\s*Penguji\s*Kelengkapan\s*Waktu\s*Output"
    )
    text = re.sub(sop_header_re, "", text)

    # 4. Hapus header/footer yang menempel di dalam baris teks
    inline_headers = [
        r"(?i)\buniversitas negeri ja[k]?arta\b",
        r"(?i)\bbuku saku akademik dan kemahasiswaan\s+\d{4}/\d{4}\b",
        r"(?i)\bbuku panduan skripsi sarjana ft\s+\d{4}\b",
        r"(?i)\bbuku pedoman akademik ft unj\s+\d{4}\b",
    ]
    for pattern in inline_headers:
        text = re.sub(pattern, "", text)

    # 5. Sambung kembali kata yang terpotong tanda hubung di akhir baris (hyphenation)
    text = re.sub(r"([a-zA-Z])-\s*\n\s*([a-zA-Z])", r"\1\2", text)

    # 6. Pertahankan pemisah paragraf agar Chunking Ukuran A tetap bekerja akurat
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = re.sub(r"[ \t]{2,}", " ", text)
    return text.strip()


def load_existing_pages(output_path):
    existing_by_doc = {}
    if not os.path.exists(output_path):
        return existing_by_doc
    with open(output_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            rec = json.loads(line)
            existing_by_doc.setdefault(rec["doc_id"], []).append(rec)
    return existing_by_doc


def load_override_pages(doc_id):
    override_path = os.path.join(OCR_OVERRIDES_DIR, f"{doc_id}.jsonl")
    if not os.path.exists(override_path):
        return None
    records = []
    with open(override_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                records.append(json.loads(line))
    return records


def extract_all(force_all=False):
    os.makedirs(PASSAGES_DIR, exist_ok=True)
    output_path = os.path.join(PASSAGES_DIR, "pages.jsonl")
    existing_by_doc = load_existing_pages(output_path)

    all_records = []
    total_pages = 0
    total_chars = 0

    print("=== MULAI EKSTRAKSI & PEMBERSIHAN PDF ===")
    for doc in DOCUMENTS:
        doc_id = doc["doc_id"]
        override_records = load_override_pages(doc_id)

        # Pertahankan halaman dokumen awal agar page number & passage_id gold (Q01-Q20) tetap konsisten
        if not force_all and doc.get("preserve_existing_pages") and doc_id in existing_by_doc:
            records = existing_by_doc[doc_id]
            doc_pages = len(records)
            doc_chars = sum(len(r.get("text", "")) for r in records)
            low_char_pages = sum(1 for r in records if len(r.get("text", "")) < 50)
            all_records.extend(records)
            total_pages += doc_pages
            total_chars += doc_chars
            print(
                f"- {doc['doc_title']} [existing]: {doc_pages} hal | "
                f"<50 kar: {low_char_pages} hal | Total: {doc_chars:,} kar"
            )
            continue

        # Gunakan override OCR jika tersedia (untuk dokumen scan penuh seperti Kalender Akademik / PKL)
        if override_records is not None:
            doc_pages = len(override_records)
            doc_chars = sum(len(r.get("text", "")) for r in override_records)
            low_char_pages = sum(1 for r in override_records if len(r.get("text", "")) < 50)
            all_records.extend(override_records)
            total_pages += doc_pages
            total_chars += doc_chars
            print(
                f"- {doc['doc_title']} [ocr_override]: {doc_pages} hal | "
                f"<50 kar: {low_char_pages} hal | Total: {doc_chars:,} kar"
            )
            continue

        pdf_path = resolve_pdf_path(doc)
        if not pdf_path:
            if doc_id in existing_by_doc:
                records = existing_by_doc[doc_id]
                all_records.extend(records)
                doc_pages = len(records)
                doc_chars = sum(len(r.get("text", "")) for r in records)
                total_pages += doc_pages
                total_chars += doc_chars
                print(f"- {doc['doc_title']} [cached]: {doc_pages} hal | Total: {doc_chars:,} kar")
            else:
                print(f"[SKIP] File tidak ditemukan di data/raw/: {doc['filename']}")
            continue

        pdf_doc = pymupdf.open(pdf_path)
        doc_pages = len(pdf_doc)
        doc_chars = 0
        low_char_pages = 0

        for page_idx in range(doc_pages):
            page_num = page_idx + 1
            raw_page_text = pdf_doc[page_idx].get_text("text")

            # Fallback OCR jika halaman masih berupa gambar (< 50 karakter)
            if len(raw_page_text.strip()) < 50:
                try:
                    tp = pdf_doc[page_idx].get_textpage_ocr(language="ind+eng", dpi=200, full=True)
                    raw_page_text = pdf_doc[page_idx].get_text("text", textpage=tp)
                except Exception:
                    pass

            cleaned = clean_text(raw_page_text)
            if len(cleaned) < 50:
                low_char_pages += 1

            record = {
                "doc_id": doc_id,
                "doc_title": doc["doc_title"],
                "page": page_num,
                "text": cleaned,
            }
            all_records.append(record)
            doc_chars += len(cleaned)

        pdf_doc.close()
        total_pages += doc_pages
        total_chars += doc_chars
        print(
            f"- {doc['doc_title']}: {doc_pages} hal | "
            f"<50 kar: {low_char_pages} hal | Total: {doc_chars:,} kar"
        )

    with open(output_path, "w", encoding="utf-8") as out_f:
        for rec in all_records:
            out_f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    print(f"\nSelesai! Total {len(DOCUMENTS)} dokumen, {total_pages} halaman ({total_chars:,} karakter) disimpan ke {output_path}")


if __name__ == "__main__":
    force = "--force" in sys.argv
    extract_all(force_all=force)
