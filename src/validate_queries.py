import os
import re
import csv
import json
try:
    from src.config import PASSAGES_DIR, EVAL_DIR
    from src.preprocess import preprocess_text
except ImportError:
    from config import PASSAGES_DIR, EVAL_DIR
    from preprocess import preprocess_text

STOPWORDS = {
    "apa", "apakah", "bagaimana", "berapa", "saja", "yang", "di", "ke", "dari",
    "dan", "atau", "untuk", "bagi", "pada", "dalam", "dengan", "sebagai",
    "mahasiswa", "unj", "ketentuan", "aturan", "prosedur", "syarat", "persyaratan",
    "dapat", "harus", "dilakukan", "berlaku", "jika", "apabila", "lama", "minimal",
    "maksimal", "jumlah", "jenis", "komponen", "mekanisme", "terhadap", "maupun"
}

def load_passages_map(jsonl_filename):
    path = os.path.join(PASSAGES_DIR, jsonl_filename)
    passage_map = {}
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                data = json.loads(line)
                passage_map[data["passage_id"]] = data
    return passage_map

def extract_keywords(question):
    words = re.findall(r"[a-zA-Z0-9]+", question.lower())
    return {w for w in words if len(w) > 2 and w not in STOPWORDS}

def check_relevance(keywords, passages_list):
    """Cocokkan kata kunci memakai stemming yang sama dengan pipeline pencarian.

    Tanpa stemming, 'pendaftaran' tidak akan cocok dengan 'mendaftarkan' sehingga
    gold passage yang benar bisa salah dilaporkan (false positive).
    """
    if not keywords or not passages_list:
        return 0.0, []
    combined_text = " ".join(p["raw_text"] for p in passages_list)
    stemmed_text = set(preprocess_text(combined_text))
    stemmed_keywords = {kw: set(preprocess_text(kw)) for kw in keywords}
    matched = [
        kw for kw, stems in stemmed_keywords.items()
        if stems and stems.issubset(stemmed_text)
    ]
    ratio = len(matched) / len(keywords)
    return ratio, matched

def validate():
    map_a = load_passages_map("passages_A.jsonl")
    map_b = load_passages_map("passages_B.jsonl")
    queries_path = os.path.join(EVAL_DIR, "queries.csv")
    report_path = os.path.join(EVAL_DIR, "cek_jawaban.txt")

    print("=== MEMERIKSA VALIDITAS ID & KESESUAIAN ISI JAWABAN ===\n")
    error_count = 0
    warn_count = 0
    total_queries = 0

    with open(queries_path, "r", encoding="utf-8") as f, open(report_path, "w", encoding="utf-8") as rep:
        reader = csv.DictReader(f)
        for row in reader:
            total_queries += 1
            qid = row["query_id"].strip()
            pertanyaan = row["pertanyaan"].strip()
            doc_target = row["doc_target"].strip()
            doc_targets = [d.strip() for d in doc_target.split(";") if d.strip()]
            keywords = extract_keywords(pertanyaan)

            gold_a_ids = [pid.strip() for pid in row["gold_passage_A"].split(";") if pid.strip()]
            gold_b_ids = [pid.strip() for pid in row["gold_passage_B"].split(";") if pid.strip()]

            found_a = []
            for pid in gold_a_ids:
                if pid not in map_a:
                    print(f"[ERROR ID] {qid}: '{pid}' tidak ditemukan di passages_A.jsonl")
                    error_count += 1
                else:
                    found_a.append(map_a[pid])
                    if not any(dt in pid for dt in doc_targets):
                        print(f"[WARN DOC] {qid}: doc_target '{doc_target}' beda dengan '{pid}'")
                        warn_count += 1

            found_b = []
            for pid in gold_b_ids:
                if pid not in map_b:
                    print(f"[ERROR ID] {qid}: '{pid}' tidak ditemukan di passages_B.jsonl")
                    error_count += 1
                else:
                    found_b.append(map_b[pid])
                    if not any(dt in pid for dt in doc_targets):
                        print(f"[WARN DOC] {qid}: doc_target '{doc_target}' beda dengan '{pid}'")
                        warn_count += 1

            # Cek kecocokan kata kunci pertanyaan vs isi teks kunci jawaban
            ratio_a, matched_a = check_relevance(keywords, found_a)
            ratio_b, matched_b = check_relevance(keywords, found_b)

            if ratio_a < 0.3 or ratio_b < 0.3:
                print(f"[CEK ISI]  {qid}: Kecocokan kata kunci rendah (A:{ratio_a:.0%}, B:{ratio_b:.0%}) -> Cek di cek_jawaban.txt")
                warn_count += 1

            # Tulis laporan lengkap berdampingan ke cek_jawaban.txt
            rep.write(f"============================================================\n")
            rep.write(f"[{qid}] ({row['topik']}) | Target: {doc_target}\n")
            rep.write(f"PERTANYAAN : {pertanyaan}\n")
            rep.write(f"KEYWORD    : {', '.join(sorted(keywords))}\n")
            rep.write(f"------------------------------------------------------------\n")
            rep.write(f"JAWABAN A ({ratio_a:.0%} cocok | match: {', '.join(sorted(matched_a))}):\n")
            for p in found_a:
                rep.write(f"  - [{p['passage_id']} | Hal.{p['page']}]: {p['raw_text']}\n")
            rep.write(f"\nJAWABAN B ({ratio_b:.0%} cocok | match: {', '.join(sorted(matched_b))}):\n")
            for p in found_b:
                rep.write(f"  - [{p['passage_id']} | Hal.{p['page']}]: {p['raw_text']}\n")
            rep.write("\n")

    print("\n=== HASIL AKHIR VALIDASI ===")
    print(f"Total query diperiksa : {total_queries} soal")
    print(f"Error ID / Kosong     : {error_count}")
    print(f"Peringatan Cek Isi    : {warn_count}")
    print(f"Laporan preview teks disimpan di: {report_path}")

if __name__ == "__main__":
    validate()