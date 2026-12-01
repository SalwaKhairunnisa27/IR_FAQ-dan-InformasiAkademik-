import math
import os
import pickle

try:
    from src.preprocess import preprocess_text
    import src.query_expansion as qe
except ImportError:
    from preprocess import preprocess_text
    import query_expansion as qe

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDEX_DIR = os.path.join(BASE, "data", "index")
_cache = {}


def load_index(chunk):
    """chunk = 'A' atau 'B'"""
    if chunk not in _cache:
        with open(os.path.join(INDEX_DIR, f"index_{chunk}.pkl"), "rb") as f:
            _cache[chunk] = pickle.load(f)
    return _cache[chunk]


def get_query_tokens(query, use_expansion=False):
    if use_expansion:
        # TODO: sesuaikan nama fungsi dengan milik Putri kalau beda
        expanded = qe.expand_query(query)
        if isinstance(expanded, str):
            return preprocess_text(expanded)
        return list(expanded)
    return preprocess_text(query)


def tfidf_search(query_tokens, index, top_k=10):
    N = index["num_docs"]
    scores = {}
    for term in query_tokens:
        if term not in index["postings"]:
            continue
        idf = math.log(N / index["df"][term])
        for pid, tf in index["postings"][term].items():
            scores[pid] = scores.get(pid, 0.0) + (1 + math.log(tf)) * idf
    return sorted(scores.items(), key=lambda x: x[1], reverse=True)[:top_k]


def bm25_search(query_tokens, index, top_k=10, k1=1.5, b=0.75):
    N = index["num_docs"]
    avgdl = index["avgdl"]
    scores = {}
    for term in query_tokens:
        if term not in index["postings"]:
            continue
        df = index["df"][term]
        idf = math.log(1 + (N - df + 0.5) / (df + 0.5))
        for pid, tf in index["postings"][term].items():
            dl = index["doc_len"][pid]
            denom = tf + k1 * (1 - b + b * dl / avgdl)
            scores[pid] = scores.get(pid, 0.0) + idf * tf * (k1 + 1) / denom
    return sorted(scores.items(), key=lambda x: x[1], reverse=True)[:top_k]


def search(query, chunk="A", model="bm25", use_expansion=False, top_k=10):
    """Fungsi utama (dipakai juga oleh Streamlit Rizkya).
    Mengembalikan list dict: passage_id, score, metadata."""
    index = load_index(chunk)
    tokens = get_query_tokens(query, use_expansion)
    if model == "bm25":
        hasil = bm25_search(tokens, index, top_k)
    else:
        hasil = tfidf_search(tokens, index, top_k)
    return [
        {"passage_id": pid, "score": s, "metadata": index["metadata"].get(pid, {})}
        for pid, s in hasil
    ]


if __name__ == "__main__":
    for r in search("Bagaimana prosedur pengajuan cuti akademik?", "A", "bm25", True, 5):
        print(r["passage_id"], round(r["score"], 3))