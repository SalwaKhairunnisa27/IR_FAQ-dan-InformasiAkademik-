import os
import csv
import json
from config import PASSAGES_DIR, EVAL_DIR

def load_valid_ids(jsonl_filename):
    path = os.path.join(PASSAGES_DIR, jsonl_filename)
    valid_ids = set()
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                data = json.loads(line)
                valid_ids.add(data["passage_id"])
    return valid_ids

def validate():
    ids_a = load_valid_ids("passages_A.jsonl")
    ids_b = load_valid_ids("passages_B.jsonl")
    queries_path = os.path.join(EVAL_DIR, "queries.csv")

    print("=== MEMERIKSA VALIDITAS PASSAGE ID DI QUERIES.CSV ===\n")
    error_count = 0
    total_queries = 0

    with open(queries_path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            total_queries += 1
            qid = row["query_id"]
            doc_target = row["doc_target"].strip()

            # Cek gold_passage_A
            gold_a = [pid.strip() for pid in row["gold_passage_A"].split(";") if pid.strip()]
            if not gold_a:
                print(f"[KOSONG] {qid}: gold_passage_A belum diisi!")
                error_count += 1
            for pid in gold_a:
                if pid not in ids_a:
                    print(f"[ERROR]  {qid}: ID '{pid}' TIDAK DITEMUKAN di passages_A.jsonl!")
                    error_count += 1
                elif doc_target not in pid:
                    print(f"[WARN]   {qid}: doc_target '{doc_target}' beda dengan ID '{pid}'")

            # Cek gold_passage_B
            gold_b = [pid.strip() for pid in row["gold_passage_B"].split(";") if pid.strip()]
            if not gold_b:
                print(f"[KOSONG] {qid}: gold_passage_B belum diisi!")
                error_count += 1
            for pid in gold_b:
                if pid not in ids_b:
                    print(f"[ERROR]  {qid}: ID '{pid}' TIDAK DITEMUKAN di passages_B.jsonl!")
                    error_count += 1
                elif doc_target not in pid:
                    print(f"[WARN]   {qid}: doc_target '{doc_target}' beda dengan ID '{pid}'")

    print("\n=== HASIL AKHIR VALIDASI ===")
    print(f"Total query diperiksa : {total_queries} soal")
    if error_count == 0:
        print("STATUS: 100% VALID! Semua passage_id ditemukan dan siap diserahkan ke tim evaluasi.")
    else:
        print(f"STATUS: Ditemukan {error_count} masalah. Perbaiki baris di atas pada queries.csv lalu jalankan ulang.")

if __name__ == "__main__":
    validate()