import json
import pickle
import time
from collections import defaultdict
from pathlib import Path

try:
    from src.preprocess import preprocess_text, save_stem_cache
except ImportError:
    from preprocess import preprocess_text, save_stem_cache

BASE_DIR = Path(__file__).resolve().parent.parent
PASSAGES_DIR = BASE_DIR / "data" / "passages"
INDEX_DIR = BASE_DIR / "data" / "index"


def build_index_from_jsonl(jsonl_path: Path) -> dict:
    postings: dict[str, dict[str, int]] = defaultdict(dict)
    df: dict[str, int] = defaultdict(int)
    doc_len: dict[str, int] = {}
    metadata: dict[str, dict] = {}

    total_tokens = 0
    num_docs = 0
    start_time = time.time()

    with jsonl_path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            record = json.loads(line)
            passage_id = record["passage_id"]
            raw_text = record.get("raw_text", "")

            tokens = preprocess_text(raw_text)
            doc_token_len = len(tokens)

            num_docs += 1
            total_tokens += doc_token_len
            doc_len[passage_id] = doc_token_len

            if num_docs % 100 == 0:
                elapsed = time.time() - start_time
                print(f"   ...{num_docs} passage diproses ({elapsed:.1f} detik)")

            metadata[passage_id] = {
                "passage_id": passage_id,
                "strategy": record.get("strategy", ""),
                "doc_id": record.get("doc_id", ""),
                "doc_title": record.get("doc_title", ""),
                "page": record.get("page", ""),
                "pasal": record.get("pasal", ""),
                "is_appendix": record.get("is_appendix", False),
                "jenjang": record.get("jenjang", "umum"),
                "word_count": record.get("word_count", 0),
                "raw_text": raw_text,
            }

            tf_map: dict[str, int] = defaultdict(int)
            for tok in tokens:
                tf_map[tok] += 1

            for term, tf in tf_map.items():
                postings[term][passage_id] = tf
                df[term] += 1

    avgdl = (total_tokens / num_docs) if num_docs > 0 else 0.0
    save_stem_cache()

    return {
        "num_docs": num_docs,
        "avgdl": avgdl,
        "doc_len": doc_len,
        "df": dict(df),
        "postings": {term: dict(p_map) for term, p_map in postings.items()},
        "metadata": metadata,
    }


def save_index(index_data: dict, out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("wb") as f:
        pickle.dump(index_data, f, protocol=pickle.HIGHEST_PROTOCOL)


def load_index(index_path: Path) -> dict:
    with index_path.open("rb") as f:
        return pickle.load(f)


def build_all_indexes() -> None:
    passages_a = PASSAGES_DIR / "passages_A.jsonl"
    passages_b = PASSAGES_DIR / "passages_B.jsonl"

    print("Membangun index untuk passages_A.jsonl...")
    idx_a = build_index_from_jsonl(passages_a)
    out_a = INDEX_DIR / "index_A.pkl"
    save_index(idx_a, out_a)
    print(f"Selesai index_A: {idx_a['num_docs']} passage, avgdl={idx_a['avgdl']:.2f} -> {out_a}")

    print("Membangun index untuk passages_B.jsonl...")
    idx_b = build_index_from_jsonl(passages_b)
    out_b = INDEX_DIR / "index_B.pkl"
    save_index(idx_b, out_b)
    print(f"Selesai index_B: {idx_b['num_docs']} passage, avgdl={idx_b['avgdl']:.2f} -> {out_b}")


if __name__ == "__main__":
    build_all_indexes()