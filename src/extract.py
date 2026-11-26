import os
import re
import json
import fitz  # PyMuPDF
from config import RAW_DIR, PASSAGES_DIR, DOCUMENTS

def clean_text(text):
    if not text:
        return ""
    # 1. Sambung kata terpotong tanda hubung di akhir baris ("maha-\nsiswa" -> "mahasiswa")
    text = re.sub(r'(\w+)-\s*\n\s*(\w+)', r'\1\2', text)
    # 2. Hapus nomor halaman tunggal (angka atau romawi)
    text = re.sub(r'^\s*\d+\s*$', '', text, flags=re.MULTILINE)
    text = re.sub(r'^\s*[ivxlcdm]+\s*$', '', text, flags=re.MULTILINE | re.IGNORECASE)
    # 3. Hapus header/footer judul dokumen berulang
    header_patterns = [
        r'Buku Pedoman Akademik FT UNJ 2025',
        r'Buku Saku Akademik dan Kemahasiswaan UNJ 2025/2026',
        r'Buku Panduan Skripsi Sarjana FT 2023',
        r'Buku Pedoman Tugas Akhir UNJ',
        r'Pedoman PKL 2025'
    ]
    for pattern in header_patterns:
        text = re.sub(pattern, '', text, flags=re.IGNORECASE)
    # 4. Rapikan spasi ganda namun pertahankan pemisah antar-paragraf (\n\n)
    paragraphs = text.split('\n\n')
    cleaned_paragraphs = []
    for p in paragraphs:
        p_clean = re.sub(r'\s+', ' ', p).strip()
        if p_clean:
            cleaned_paragraphs.append(p_clean)
    return '\n\n'.join(cleaned_paragraphs)

def extract_all_pdfs():
    os.makedirs(PASSAGES_DIR, exist_ok=True)
    output_path = os.path.join(PASSAGES_DIR, "pages.jsonl")
    total_pages = 0
    total_chars = 0
    
    print("=== MULAI EKSTRAKSI PDF ===")
    with open(output_path, "w", encoding="utf-8") as out_file:
        for doc in DOCUMENTS:
            pdf_path = os.path.join(RAW_DIR, doc["filename"])
            if not os.path.exists(pdf_path):
                print(f"[PERINGATAN] File tidak ditemukan: {pdf_path}")
                continue
                
            pdf = fitz.open(pdf_path)
            doc_chars = 0
            empty_pages = 0
            
            for page_num in range(len(pdf)):
                page = pdf[page_num]
                raw_text = page.get_text("text")
                cleaned = clean_text(raw_text)
                char_len = len(cleaned)
                
                if char_len < 50:
                    empty_pages += 1
                    
                record = {
                    "doc_id": doc["doc_id"],
                    "doc_title": doc["doc_title"],
                    "page": page_num + 1,
                    "char_count": char_len,
                    "text": cleaned
                }
                out_file.write(json.dumps(record, ensure_ascii=False) + "\n")
                doc_chars += char_len
                total_pages += 1
                
            total_chars += doc_chars
            print(f"- {doc['doc_title']}: {len(pdf)} hal | <50 kar: {empty_pages} hal | Total: {doc_chars:,} kar")

    print(f"\nSelesai! Total {total_pages} halaman ({total_chars:,} karakter) disimpan ke {output_path}")

if __name__ == "__main__":
    extract_all_pdfs()