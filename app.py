"""Streamlit UI - Pencarian FAQ & Peraturan Akademik UNJ.

Jalankan dari root repo:  streamlit run app.py
"""
import html
import re
from pathlib import Path

import pandas as pd
import streamlit as st

from src.preprocess import preprocess_text
from src.query_expansion import expand_query
from src.ranker import get_query_tokens, load_index, search

BASE_DIR = Path(__file__).resolve().parent
EVAL_DIR = BASE_DIR / "data" / "eval"

st.set_page_config(page_title="Cari Info Akademik UNJ", page_icon="🔎", layout="wide")

WORD_RE = re.compile(r"([A-Za-z0-9]+)")
MARK_STYLE = "background:#ffe066;color:#000;padding:0 2px;border-radius:3px;"


# ---------------------------------------------------------------- helpers
@st.cache_resource(show_spinner="Memuat indeks...")
def warmup_indexes():
    load_index("A")
    load_index("B")
    return True


@st.cache_data(show_spinner=False)
def load_example_queries(n=8):
    path = EVAL_DIR / "queries.csv"
    if not path.exists():
        return []
    df = pd.read_csv(path)
    return df["pertanyaan"].dropna().tolist()[:n]


@st.cache_data(show_spinner=False)
def stem_word(word):
    """Pre-processing yang sama persis dengan dokumen & query."""
    return tuple(preprocess_text(word))


def highlight(text, query_tokens):
    """Highlight kata di teks asli yang stem-nya cocok dengan token query."""
    qset = set(query_tokens)
    out = []
    for i, part in enumerate(WORD_RE.split(text)):
        safe = html.escape(part)
        if i % 2 == 1 and qset.intersection(stem_word(part)):
            out.append(f'<mark style="{MARK_STYLE}">{safe}</mark>')
        else:
            out.append(safe)
    return "".join(out).replace("\n", "<br>")


def set_query(q):
    st.session_state["query"] = q


def config_label(row):
    label = f"{row['chunk']} + {str(row['model']).upper()}"
    return label + (" + QE" if row["expansion"] else "")


# ---------------------------------------------------------------- sidebar
warmup_indexes()

with st.sidebar:
    st.header("⚙️ Pengaturan")
    chunk = st.radio(
        "Ukuran chunking",
        ["A", "B"],
        format_func=lambda x: {
            "A": "Ukuran A (1.026 passage)",
            "B": "Ukuran B (1.948 passage)",
        }[x],
    )
    model = st.radio(
        "Model ranking",
        ["bm25", "tfidf"],
        format_func=lambda m: "BM25" if m == "bm25" else "TF-IDF",
    )
    use_expansion = st.toggle("Query expansion (sinonim)", value=False)
    st.caption(
        "Catatan: pada evaluasi 20 query, expansion cenderung menurunkan "
        "skor (lihat tab Evaluasi)."
    )
    top_k = st.slider("Jumlah hasil", 1, 10, 5)

# ---------------------------------------------------------------- main
st.title("🔎 Pencarian FAQ & Informasi Akademik UNJ")
st.caption(
    "Temukan jawaban dari buku pedoman akademik, panduan skripsi, dan PKL "
    "tanpa membaca seluruh dokumen."
)

tab_cari, tab_eval = st.tabs(["🔎 Pencarian", "📊 Evaluasi"])

with tab_cari:
    if "query" not in st.session_state:
        st.session_state["query"] = ""

    query = st.text_input(
        "Pertanyaan",
        key="query",
        placeholder="Contoh: Bagaimana prosedur pengajuan cuti akademik?",
    )

    examples = load_example_queries()
    if examples:
        st.caption("Coba contoh pertanyaan:")
        cols = st.columns(2)
        for i, q in enumerate(examples):
            cols[i % 2].button(q, key=f"ex_{i}", on_click=set_query, args=(q,))

    if query.strip():
        results = search(query, chunk, model, use_expansion, top_k)
        qtokens = get_query_tokens(query, use_expansion)

        with st.expander("Detail pemrosesan query"):
            if use_expansion:
                st.write("Query setelah expansion:", expand_query(query))
            st.write("Token query (setelah pre-processing):", ", ".join(qtokens) or "-")
            st.write(
                f"Konfigurasi: chunking {chunk} · "
                f"{'BM25' if model == 'bm25' else 'TF-IDF'} · "
                f"expansion {'ON' if use_expansion else 'OFF'}"
            )

        if not results:
            st.warning("Tidak ada passage yang cocok. Coba ubah kata kunci.")

        for rank, r in enumerate(results, 1):
            meta = r["metadata"]
            pasal = meta.get("pasal") or "-"
            pasal_txt = pasal if pasal != "-" else "tidak tercantum"
            with st.container(border=True):
                st.markdown(f"**#{rank} · {meta.get('doc_title', '-')}**")
                st.caption(
                    f"📄 Halaman {meta.get('page', '-')} · 📑 Pasal: {pasal_txt} · "
                    f"⭐ Skor {r['score']:.3f} · `{r['passage_id']}`"
                )
                st.html(
                    '<div style="line-height:1.6">'
                    + highlight(meta.get("raw_text", ""), qtokens)
                    + "</div>"
                )

with tab_eval:
    st.subheader("Ringkasan evaluasi")
    path = EVAL_DIR / "hasil_evaluasi.csv"
    if path.exists():
        df = pd.read_csv(path)
        st.dataframe(df, hide_index=True)
        chart_df = df.copy()
        chart_df["konfigurasi"] = chart_df.apply(config_label, axis=1)
        st.bar_chart(chart_df.set_index("konfigurasi")[["Success@1", "Success@3", "MRR"]])
        st.caption(
            "A/B = ukuran chunking · QE = query expansion. "
            "Metrik: Success@1, Success@3, dan MRR."
        )
    else:
        st.info("File data/eval/hasil_evaluasi.csv belum ada. Jalankan `python src/evaluate.py`.")

    per_query = EVAL_DIR / "hasil_per_query.csv"
    if per_query.exists():
        with st.expander("Hasil per query"):
            st.dataframe(pd.read_csv(per_query), hide_index=True)