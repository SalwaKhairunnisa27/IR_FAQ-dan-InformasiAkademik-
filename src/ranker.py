import difflib
import math
import os
import pickle
import re

try:
    from src.preprocess import preprocess_text
    import src.query_expansion as qe
except ImportError:
    from preprocess import preprocess_text
    import query_expansion as qe

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDEX_DIR = os.path.join(BASE, "data", "index")
_cache = {}

PASCA_QUERY_RE = re.compile(r"\b(magister|doktor|pascasarjana|s2|s3|tesis|disertasi)\b", re.IGNORECASE)
APPENDIX_QUERY_RE = re.compile(r"\b(lampiran|template|contoh|formulir|sampul)\b", re.IGNORECASE)
DEFINITION_QUERY_RE = re.compile(
    r"\b(apaan|apasih|apasi|apa\s+itu|itu\s+apa|pengertian|definisi|artinya|maksudnya|singkatan)\b",
    re.IGNORECASE,
)
PRODI_CURRICULUM_QUERY_RE = re.compile(
    r"\b(mata\s+kuliah|matkul|deskripsi|silabus|cpl|profil\s+lulusan|visi|misi|"
    r"gelar|kurikulum|akreditasi|koorprodi|elektro|mesin|sipil|informatika|"
    r"manufaktur|otomasi|tata\s+boga|tata\s+busana|rias|rkk|logistik|pelabuhan|sti|ptik)\b",
    re.IGNORECASE,
)
DEFINITION_TEXT_RE = re.compile(
    r"\b(merupakan|adalah|yaitu|dimaksud\s+dengan|diartikan\s+sebagai|pengertian|ketentuan\s+umum|bagian\s+1\s*:\s*pendahuluan)\b",
    re.IGNORECASE,
)

# Singkatan akademis UNJ yang tidak ambigu (tidak mencampur skripsi <-> tugas akhir)
SAFE_ACRONYMS = {
    "ta": "tugas akhir",
    "pkl": "praktik kerja lapangan",
    "krs": "kartu rencana studi",
    "khs": "kartu hasil studi",
    "ukt": "uang kuliah tunggal",
    "ipk": "indeks prestasi kumulatif",
    "ips": "indeks prestasi semester",
    "sks": "satuan kredit semester",
    "skpi": "surat keterangan pendamping ijazah",
    "edom": "evaluasi dosen oleh mahasiswa",
    "dosbing": "dosen pembimbing",
    "dospem": "dosen pembimbing",
}


def load_index(chunk):
    """chunk = 'A' atau 'B'"""
    if chunk not in _cache:
        with open(os.path.join(INDEX_DIR, f"index_{chunk}.pkl"), "rb") as f:
            _cache[chunk] = pickle.load(f)
    return _cache[chunk]


def _expand_safe_acronyms(query: str) -> str:
    ql = query.lower()
    extra = []
    for tok in re.findall(r"[a-z0-9]+", ql):
        if tok in SAFE_ACRONYMS:
            extra.append(SAFE_ACRONYMS[tok])
    # Jembatani istilah mahasiswa ('kuliah berapa tahun') ke istilah dokumen ('semester', 'masa belajar')
    if any(w in ql for w in ["tahun", "lama", "durasi"]) and any(
        w in ql for w in ["kuliah", "lulus", "studi", "belajar", "skripsi"]
    ):
        extra.append("semester masa belajar masa tempuh masa studi")
    if "lulus" in ql and any(w in ql for w in ["kuliah", "tahun", "sks", "lama"]):
        extra.append("beban belajar penyelesaian studi")
    if not extra:
        return query
    return f"{query} " + " ".join(extra)


def _fix_typos_with_vocab(tokens: list[str], index: dict) -> list[str]:
    """Koreksi typo ringan (mis. waisuda -> wisuda, udisium -> yudisium) memakai kosakata indeks."""
    postings = index.get("postings", {})
    if not postings:
        return tokens
    vocab = [t for t, df_val in index.get("df", {}).items() if len(t) >= 4 and df_val >= 2]
    fixed: list[str] = []
    for tok in tokens:
        if tok in postings or len(tok) < 4 or tok.isdigit():
            fixed.append(tok)
            continue
        matches = difflib.get_close_matches(tok, vocab, n=1, cutoff=0.78)
        fixed.append(matches[0] if matches else tok)
    return fixed


def get_query_tokens(query, use_expansion=False):
    if use_expansion:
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


def _apply_smart_rerank(query, candidates, metadata_map, hide_appendix=True, focus_sarjana=True):
    """Turunkan bobot lampiran/pascasarjana & utamakan definisi bila query menanyakan pengertian."""
    wants_appendix = bool(APPENDIX_QUERY_RE.search(query))
    wants_pasca = bool(PASCA_QUERY_RE.search(query))
    wants_prodi_detail = bool(PRODI_CURRICULUM_QUERY_RE.search(query))
    raw_tokens = preprocess_text(query)
    is_definition = bool(DEFINITION_QUERY_RE.search(query)) or (len(raw_tokens) <= 2)

    expanded_q = _expand_safe_acronyms(query)
    q_words = [w for w in re.findall(r"[a-z0-9]+", expanded_q.lower()) if len(w) >= 2]
    long_words = [w for w in q_words if len(w) > 3]

    reranked = []
    for pid, score in candidates:
        meta = metadata_map.get(pid, {})
        adj = score
        if hide_appendix and not wants_appendix and meta.get("is_appendix"):
            adj *= 0.25
        if focus_sarjana and not wants_pasca:
            jenjang = meta.get("jenjang", "umum")
            if jenjang == "pascasarjana":
                adj *= 0.45
            elif jenjang == "sarjana":
                adj *= 1.08

        # Pada Pedoman Akademik, hal. 1-92 adalah peraturan umum; hal. >92 adalah silabus/profil per prodi
        page_num = int(meta.get("page") or 999)
        if not wants_prodi_detail and meta.get("doc_id") == "pedoman_akademik_2025" and page_num > 92:
            adj *= 0.42

        ql = query.lower()
        raw_lower = meta.get("raw_text", "").lower()
        if "persyaratan" in ql or "syarat" in ql:
            if "persyaratan peserta" in raw_lower or "persyaratan mahasiswa" in raw_lower or "prasyarat mahasiswa" in raw_lower:
                adj *= 1.35
        if "daftar pustaka" in ql:
            if "penulisan pustaka dalam daftar pustaka" in raw_lower or "ke bawah menurut abjad" in raw_lower:
                adj *= 1.65
            elif "peneliti menuliskan sejumlah nama pengarang" in raw_lower:
                adj *= 0.40
        if "penilaian" in ql or "laporan" in ql:
            if "sistem penilaian" in raw_lower or "komponen penilaian" in raw_lower or "kelengkapan seminar" in raw_lower or "sistematika laporan" in raw_lower:
                adj *= 1.35

        raw_text = meta.get("raw_text", "")
        raw_head = raw_text[:240].lower()
        head_hits = sum(1 for w in long_words if w in raw_head)
        if head_hits:
            adj *= 1.0 + min(0.25, 0.06 * head_hits)

        if is_definition:
            if DEFINITION_TEXT_RE.search(raw_head):
                adj *= 1.65
            elif DEFINITION_TEXT_RE.search(raw_text[:600]):
                adj *= 1.30
            # Dokumen halaman awal (Bab I / Bagian 1 / Ketentuan Umum) lebih sering berisi definisi
            page_num = int(meta.get("page") or 999)
            if page_num <= 15:
                adj *= 1.15

        reranked.append((pid, adj))

    reranked.sort(key=lambda x: x[1], reverse=True)
    return reranked


def search(
    query,
    chunk="A",
    model="bm25",
    use_expansion=False,
    top_k=10,
    hide_appendix=False,
    focus_sarjana=False,
):
    """Fungsi utama pencarian.
    Mengembalikan list dict: passage_id, score, metadata.
    """
    index = load_index(chunk)
    smart_mode = hide_appendix or focus_sarjana
    effective_query = _expand_safe_acronyms(query) if (smart_mode and not use_expansion) else query
    tokens = get_query_tokens(effective_query, use_expansion)
    if smart_mode:
        tokens = _fix_typos_with_vocab(tokens, index)
    pool_k = max(top_k * 5, 50) if smart_mode else top_k

    if model == "bm25":
        hasil = bm25_search(tokens, index, pool_k)
    else:
        hasil = tfidf_search(tokens, index, pool_k)

    if smart_mode:
        hasil = _apply_smart_rerank(
            query,
            hasil,
            index["metadata"],
            hide_appendix=hide_appendix,
            focus_sarjana=focus_sarjana,
        )[:top_k]

    return [
        {"passage_id": pid, "score": s, "metadata": index["metadata"].get(pid, {})}
        for pid, s in hasil
    ]


if __name__ == "__main__":
    for r in search("TA apaan", "A", "bm25", False, 5, True, True):
        print(r["passage_id"], round(r["score"], 3), r["metadata"]["raw_text"][:100])
