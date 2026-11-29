import os
import re
import json
from config import PASSAGES_DIR, CHUNK_B_SIZE, CHUNK_B_OVERLAP

def clean_chunk_text(text):
    # Hapus artefak karakter bagan dari hasil konversi OCR PKL
    text = re.sub(r"[田租]+", "", text)
    # Rapikan spasi ganda yang muncul setelah penghapusan karakter
    text = re.sub(r"\s{2,}", " ", text)
    return text.strip()

def detect_pasal(text, current_pasal):
    match = re.search(r'(Pasal\s+\d+|BAB\s+[IVX]+)', text, re.IGNORECASE)
    if match:
        return match.group(0).title()
    return current_pasal

def chunk_strategy_a(pages):
    passages = []
    current_pasal = "-"
    for page_data in pages:
        text = clean_chunk_text(page_data["text"])
        if len(text) < 30:
            continue
        raw_blocks = re.split(r'\n\n+|(?=\bPasal\s+\d+\b)', page_data["text"])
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
            else:
                final_text = clean_chunk_text((buffer + " " + block) if buffer else block)
                buffer = ""
                passages.append({
                    "passage_id": f"A_{page_data['doc_id']}_p{page_data['page']}_{idx:02d}",
                    "strategy": "A",
                    "doc_id": page_data["doc_id"],
                    "doc_title": page_data["doc_title"],
                    "page": page_data["page"],
                    "pasal": current_pasal,
                    "word_count": len(final_text.split()),
                    "raw_text": final_text
                })
                idx += 1
        if buffer and len(buffer.split()) >= 10:
            final_buffer = clean_chunk_text(buffer)
            passages.append({
                "passage_id": f"A_{page_data['doc_id']}_p{page_data['page']}_{idx:02d}",
                "strategy": "A",
                "doc_id": page_data["doc_id"],
                "doc_title": page_data["doc_title"],
                "page": page_data["page"],
                "pasal": current_pasal,
                "word_count": len(final_buffer.split()),
                "raw_text": final_buffer
            })
    return passages

def chunk_strategy_b(pages):
    passages = []
    current_pasal = "-"
    step = CHUNK_B_SIZE - CHUNK_B_OVERLAP
    for page_data in pages:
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
                "passage_id": f"B_{page_data['doc_id']}_p{page_data['page']}_{idx:02d}",
                "strategy": "B",
                "doc_id": page_data["doc_id"],
                "doc_title": page_data["doc_title"],
                "page": page_data["page"],
                "pasal": current_pasal,
                "word_count": len(chunk_words),
                "raw_text": chunk_text
            })
            idx += 1
            if start + CHUNK_B_SIZE >= len(words):
                break
    return passages

def run_chunking():
    pages_path = os.path.join(PASSAGES_DIR, "pages.jsonl")
    with open(pages_path, "r", encoding="utf-8") as f:
        pages = [json.loads(line) for line in f]
        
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