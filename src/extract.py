import os
import re
import json
import pymupdf
from config import DOCUMENTS, RAW_DIR, PASSAGES_DIR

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
        r"(?im)^\s*(halaman|hal\.?|page)\s*\d+(\s*dari\s*\d+)?\s*$",
        r"(?im)^\s*[-–—]?\s*\d+\s*[-–—]?\s*$",        # Nomor halaman angka Arab berdiri sendiri
        r"(?im)^\s*[-–—]?\s*[ivxlcdm]+\s*[-–—]?\s*$"  # Nomor halaman angka Romawi berdiri sendiri
    ]
    for pattern in header_footer_patterns:
        text = re.sub(pattern, "", text)

    # 3. Hapus header/footer yang menempel di dalam baris teks
    inline_headers = [
        r"(?i)\buniversitas negeri ja[k]?arta\b",
        r"(?i)\bbuku saku akademik dan kemahasiswaan\s+\d{4}/\d{4}\b",
        r"(?i)\bbuku panduan skripsi sarjana ft\s+\d{4}\b",
        r"(?i)\bbuku pedoman akademik ft unj\s+\d{4}\b",
    ]
    for pattern in inline_headers:
        text = re.sub(pattern, "", text)

    # 4. Sambung kembali kata yang terpotong tanda hubung di akhir baris (hyphenation)
    text = re.sub(r"([a-zA-Z])-\s*\n\s*([a-zA-Z])", r"\1\2", text)

    # 5. Pertahankan pemisah paragraf agar Chunking Ukuran A tetap bekerja akurat
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = re.sub(r"[ \t]{2,}", " ", text)
    return text.strip()

def extract_all():
    os.makedirs(PASSAGES_DIR, exist_ok=True)
    output_path = os.path.join(PASSAGES_DIR, "pages.jsonl")

    total_pages = 0
    total_chars = 0

    print("=== MULAI EKSTRAKSI & PEMBERSIHAN PDF ===")
    with open(output_path, "w", encoding="utf-8") as out_f:
        for doc in DOCUMENTS:
            pdf_path = os.path.join(RAW_DIR, doc["filename"])
            if not os.path.exists(pdf_path):
                print(f"[SKIP] File tidak ditemukan: {pdf_path}")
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
                    "doc_id": doc["doc_id"],
                    "doc_title": doc["doc_title"],
                    "page": page_num,
                    "text": cleaned
                }
                out_f.write(json.dumps(record, ensure_ascii=False) + "\n")
                doc_chars += len(cleaned)

            total_pages += doc_pages
            total_chars += doc_chars
            print(f"- {doc['doc_title']}: {doc_pages} hal | <50 kar: {low_char_pages} hal | Total: {doc_chars:,} kar")

    print(f"\nSelesai! Total {total_pages} halaman ({total_chars:,} karakter) disimpan ke {output_path}")

if __name__ == "__main__":
    extract_all()