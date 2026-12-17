"""Streamlit UI - Pencarian FAQ & Peraturan Akademik UNJ.

Jalankan dari root repo:  python -m streamlit run app.py
"""
import html
import json
import re
from pathlib import Path

import pandas as pd
import streamlit as st

from src.chatbot import no_result_reply, small_talk_reply
from src.config import DOCUMENTS, get_doc_map, get_pdf_url, resolve_pdf_path
from src.preprocess import preprocess_text
from src.query_expansion import expand_query
from src.ranker import get_query_tokens, load_index, search
from src.summarizer import summarize_results

BASE_DIR = Path(__file__).resolve().parent
EVAL_DIR = BASE_DIR / "data" / "eval"
PAGES_PATH = BASE_DIR / "data" / "passages" / "pages.jsonl"

st.set_page_config(
    page_title="Cari Info Akademik UNJ",
    layout="wide",
    initial_sidebar_state="expanded",
)

WORD_RE = re.compile(r"([A-Za-z0-9]+)")
MARK_STYLE = "background:#ffe066;color:#000;padding:0 2px;border-radius:3px;"


# ---------------------------------------------------------------- helpers
@st.cache_resource(show_spinner="Memuat indeks...")
def warmup_indexes():
    idx_a = load_index("A")
    idx_b = load_index("B")
    return idx_a["num_docs"], idx_b["num_docs"]


@st.cache_data(show_spinner=False)
def load_pages_data():
    pages_map = {}
    max_pages = {}
    if not PAGES_PATH.exists():
        return pages_map, max_pages
    with PAGES_PATH.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            rec = json.loads(line)
            doc_id = rec["doc_id"]
            page = int(rec["page"])
            pages_map[(doc_id, page)] = rec.get("text", "")
            if page > max_pages.get(doc_id, 0):
                max_pages[doc_id] = page
    return pages_map, max_pages


@st.cache_data(show_spinner=False)
def load_example_queries(n=6):
    path = EVAL_DIR / "queries.csv"
    if not path.exists():
        return []
    df = pd.read_csv(path)
    qs = df["pertanyaan"].dropna().tolist()
    # Ambil campuran topik: akademik, skripsi, PKL, yudisium, UKT
    preferred = [0, 3, 12, 21, 24, 27]
    picked = [qs[i] for i in preferred if i < len(qs)]
    return picked[:n] if picked else qs[:n]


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


def clear_chat():
    st.session_state["chat"] = []


def answer_chat(prompt):
    """Satu jalur jawaban chat: sapaan -> pencarian -> ringkasan / balasan ramah."""
    sapaan = small_talk_reply(prompt)
    if sapaan:
        return sapaan, [], load_example_queries()[:4], "sapaan"

    hasil = search(
        prompt,
        chunk=chunk,
        model=model,
        use_expansion=use_expansion,
        top_k=5,
        hide_appendix=hide_appendix,
        focus_sarjana=focus_sarjana,
    )
    if not hasil:
        # Tidak ketemu = negative error (false negative): beri jalan keluar, bukan error.
        jawaban, saran = no_result_reply(prompt, load_example_queries())
        return jawaban, [], saran, "tidak_ketemu"

    summary = summarize_results(
        prompt,
        hasil,
        pages_map=pages_map,
        focus_sarjana=focus_sarjana,
    )
    if summary:
        return format_summary_markdown(summary), summary["sources"], [], "dijawab"

    top = hasil[0]["metadata"]
    jawaban = (
        f"{top.get('raw_text', '').strip()}\n\n"
        f"**Sumber:** {top.get('doc_title', '-')}, halaman {top.get('page', '-')}"
    )
    sources = [{
        "doc_id": top.get("doc_id", ""),
        "doc_title": top.get("doc_title", "-"),
        "page": top.get("page", "-"),
        "pasal": top.get("pasal", "-"),
    }]
    return jawaban, sources, [], "dijawab"


def send_chat_message(text):
    """Tambah pesan user + jawaban assistant (dipakai input & tombol saran)."""
    jawaban, sources, saran, kinds = answer_chat(text)
    st.session_state["chat"].append({"role": "user", "content": text})
    st.session_state["chat"].append({
        "role": "assistant",
        "content": jawaban,
        "sources": sources,
        "suggestions": saran,
        "kind": kinds,
        "feedback": None,
    })


def give_feedback(msg_idx, label):
    """Catat masukan pengguna: positif = jawaban tepat, negatif = jawaban salah."""
    pesan = st.session_state["chat"][msg_idx]
    if pesan.get("feedback") is None and pesan["role"] == "assistant":
        pesan["feedback"] = label


def open_source_dialog(doc_id, page):
    st.session_state["viewer_doc_id"] = doc_id
    st.session_state["viewer_page"] = int(page)
    show_source_modal()


@st.dialog("Sumber Dokumen Resmi", width="large")
def show_source_modal():
    doc_map = get_doc_map()
    doc_id = st.session_state.get("viewer_doc_id", "")
    page = int(st.session_state.get("viewer_page", 1))
    doc_info = doc_map.get(doc_id, {})
    max_p = max_pages_map.get(doc_id, 1)
    page = max(1, min(page, max_p))

    st.subheader(doc_info.get("doc_title", doc_id))
    col_prev, col_info, col_next, col_dl = st.columns([1, 2, 1, 2])
    with col_prev:
        if st.button("◀ Halaman Sebelumnya", disabled=(page <= 1), use_container_width=True):
            st.session_state["viewer_page"] = page - 1
            st.rerun(scope="fragment")
    with col_info:
        st.markdown(
            f"<div style='text-align:center;padding-top:6px'><b>Halaman {page}</b> dari {max_p}</div>",
            unsafe_allow_html=True,
        )
    with col_next:
        if st.button("Halaman Berikutnya ▶", disabled=(page >= max_p), use_container_width=True):
            st.session_state["viewer_page"] = page + 1
            st.rerun(scope="fragment")
    with col_dl:
        pdf_url = get_pdf_url(doc_id)
        pdf_path = resolve_pdf_path(doc_id)
        if pdf_url:
            st.link_button(pdf_link_label(pdf_url), pdf_url, use_container_width=True)
        elif pdf_path:
            with open(pdf_path, "rb") as f:
                st.download_button(
                    "Unduh PDF Asli",
                    data=f.read(),
                    file_name=Path(pdf_path).name,
                    mime="application/pdf",
                    use_container_width=True,
                )
        else:
            st.caption(f"File: `{doc_info.get('filename', '-')}`")

    st.divider()
    page_text = pages_map.get((doc_id, page), "")
    if page_text:
        st.text_area(
            "Isi Halaman",
            value=page_text,
            height=420,
            label_visibility="collapsed",
        )
    else:
        st.info("Halaman ini tidak memiliki teks terbaca (kemungkinan sampul atau gambar).")


def pdf_link_label(url):
    return "📄 Baca / Unduh PDF" if "/file/d/" in url else "📂 Buka Folder PDF"


def render_source_buttons(sources, key_prefix):
    """Tampilkan tombol link sumber dokumen yang dapat diklik untuk membuka halaman asli."""
    if not sources:
        return
    st.markdown("**Sumber Dokumen Terkait (klik untuk baca halaman):**")
    cols = st.columns(min(len(sources), 2))
    for i, src in enumerate(sources):
        col = cols[i % 2]
        pasal_info = f" • {src['pasal']}" if src.get("pasal") and src["pasal"] != "-" else ""
        label = f"📖 {src['doc_title']} (Hal. {src['page']}{pasal_info})"
        with col:
            if st.button(label, key=f"{key_prefix}_src_{i}_{src['doc_id']}_{src['page']}", use_container_width=True):
                open_source_dialog(src["doc_id"], src["page"])


def format_summary_markdown(summary):
    """Format hasil ringkasan menjadi teks jawaban yang manusiawi dan step-by-step."""
    lead_src = summary["lead_source"]
    lines = [
        f"{summary['lead']} *(Sumber: {lead_src['doc_title']}, hal. {lead_src['page']})*"
    ]
    if summary["steps"]:
        lines.append("\n**Rincian & Langkah Terkait:**")
        for idx, step in enumerate(summary["steps"], 1):
            lines.append(
                f"{idx}. {step['text']} *({step['doc_title']}, hal. {step['page']})*"
            )
    return "\n".join(lines)


# ---------------------------------------------------------------- warmup & sidebar
count_a, count_b = warmup_indexes()
pages_map, max_pages_map = load_pages_data()

with st.sidebar:
    st.header("Pengaturan Pencarian")
    st.caption(f"Korpus aktif: **{len(DOCUMENTS)} dokumen PDF resmi UNJ**")
    chunk = st.radio(
        "Ukuran chunking",
        ["A", "B"],
        format_func=lambda x: {
            "A": f"Ukuran A ({count_a:,} passage)",
            "B": f"Ukuran B ({count_b:,} passage)",
        }[x],
    )
    model = st.radio(
        "Model ranking",
        ["bm25", "tfidf"],
        format_func=lambda m: "BM25" if m == "bm25" else "TF-IDF",
    )
    use_expansion = st.toggle("Query expansion (sinonim)", value=False)
    st.caption(
        "Catatan: pada evaluasi, expansion cenderung menurunkan skor "
        "(lihat tab Evaluasi)."
    )
    st.divider()
    st.subheader("Filter Relevansi")
    focus_sarjana = st.toggle("Fokus jenjang Sarjana (S1)", value=True)
    hide_appendix = st.toggle("Sembunyikan lampiran/template", value=True)
    top_k = st.slider("Jumlah hasil", 1, 10, 5)

# ---------------------------------------------------------------- main
st.title("Pencarian FAQ & Informasi Akademik UNJ")
st.caption(
    "Cari aturan kuliah, skripsi, tugas akhir, PKL, yudisium, UKT, hingga kalender akademik "
    "dengan ringkasan cepat dan tautan langsung ke sumber dokumennya."
)

tab_cari, tab_chat, tab_docs, tab_eval = st.tabs(
    ["Pencarian", "Tanya Jawab", "Daftar Dokumen", "Evaluasi"]
)

# ---------------------------------------------------------------- tab pencarian
with tab_cari:
    if "query" not in st.session_state:
        st.session_state["query"] = ""

    query = st.text_input(
        "Pertanyaan",
        key="query",
        placeholder="Contoh: Apa syarat skripsi di UNJ? / Kapan batas akhir pembayaran UKT?",
    )

    examples = load_example_queries()
    if examples:
        st.caption("Coba contoh pertanyaan:")
        ex_cols = st.columns(2)
        for i, q in enumerate(examples):
            with ex_cols[i % 2]:
                st.button(q, key=f"ex_{i}", on_click=set_query, args=(q,), use_container_width=True)

    if query.strip():
        results = search(
            query,
            chunk=chunk,
            model=model,
            use_expansion=use_expansion,
            top_k=top_k,
            hide_appendix=hide_appendix,
            focus_sarjana=focus_sarjana,
        )
        qtokens = get_query_tokens(query, use_expansion)

        with st.expander("Detail pemrosesan query"):
            if use_expansion:
                st.write("Query setelah expansion:", expand_query(query))
            st.write("Token query (setelah pre-processing):", ", ".join(qtokens) or "-")
            st.write(
                f"Konfigurasi: chunking {chunk} | "
                f"{'BM25' if model == 'bm25' else 'TF-IDF'} | "
                f"expansion {'ON' if use_expansion else 'OFF'} | "
                f"fokus S1 {'ON' if focus_sarjana else 'OFF'}"
            )

        if not results:
            st.warning("Tidak ada passage yang cocok. Coba ubah kata kunci.")
        else:
            summary = summarize_results(
                query,
                results,
                pages_map=pages_map,
                focus_sarjana=focus_sarjana,
            )
            if summary:
                with st.container(border=True):
                    st.markdown("### Ringkasan Jawaban")
                    st.markdown(format_summary_markdown(summary))
                    render_source_buttons(summary["sources"], key_prefix="search_sum")

            st.subheader("Kutipan Passage Sumber")
            for rank, r in enumerate(results, 1):
                meta = r["metadata"]
                pasal = meta.get("pasal") or "-"
                pasal_txt = pasal if pasal != "-" else "tidak tercantum"
                jenjang = meta.get("jenjang", "umum")
                with st.container(border=True):
                    col_title, col_btn = st.columns([4, 1])
                    with col_title:
                        st.markdown(f"**#{rank} | {meta.get('doc_title', '-')}**")
                        st.caption(
                            f"Halaman {meta.get('page', '-')} | Pasal: {pasal_txt} | "
                            f"Jenjang: {jenjang} | Skor {r['score']:.3f} | `{r['passage_id']}`"
                        )
                    with col_btn:
                        if st.button(
                            f"📖 Hal. {meta.get('page', '-')}",
                            key=f"open_rank_{rank}_{r['passage_id']}",
                            use_container_width=True,
                        ):
                            open_source_dialog(meta.get("doc_id", ""), meta.get("page", 1))

                    st.html(
                        '<div style="line-height:1.6">'
                        + highlight(meta.get("raw_text", ""), qtokens)
                        + "</div>"
                    )

# ---------------------------------------------------------------- tab tanya jawab
with tab_chat:
    st.subheader("Tanya Jawab Asisten Akademik UNJ")
    st.caption(
        "Jawaban dirangkum secara terstruktur dan step-by-step langsung dari dokumen resmi UNJ "
        "(tanpa model bahasa berbayar, bebas halusinasi)."
    )

    if "chat" not in st.session_state:
        st.session_state["chat"] = []

    for msg_idx, m in enumerate(st.session_state["chat"]):
        with st.chat_message(m["role"]):
            st.markdown(m["content"])
            if m.get("sources"):
                render_source_buttons(m["sources"], key_prefix=f"chat_{msg_idx}")
            if m.get("suggestions"):
                sug_cols = st.columns(2)
                for i, saran in enumerate(m["suggestions"]):
                    with sug_cols[i % 2]:
                        st.button(
                            saran,
                            key=f"chat_saran_{msg_idx}_{i}",
                            on_click=send_chat_message,
                            args=(saran,),
                            use_container_width=True,
                        )
            if m["role"] == "assistant" and m.get("kind") != "sapaan":
                fb_cols = st.columns([1, 1, 3])
                with fb_cols[0]:
                    st.button(
                        "👍 Membantu",
                        key=f"fb_pos_{msg_idx}",
                        on_click=give_feedback,
                        args=(msg_idx, "positif"),
                        disabled=m.get("feedback") is not None,
                    )
                with fb_cols[1]:
                    st.button(
                        "👎 Tidak membantu",
                        key=f"fb_neg_{msg_idx}",
                        on_click=give_feedback,
                        args=(msg_idx, "negatif"),
                        disabled=m.get("feedback") is not None,
                    )
                if m.get("feedback"):
                    label = "positif" if m["feedback"] == "positif" else "negatif"
                    fb_cols[2].caption(f"Masukan tercatat: {label}")

    prompt = st.chat_input(
        "Tanyakan seputar akademik, skripsi, PKL, yudisium, atau UKT..."
    )
    if prompt:
        send_chat_message(prompt)
        st.rerun()

    if st.session_state["chat"]:
        st.button("Hapus percakapan", on_click=clear_chat)

# ---------------------------------------------------------------- tab daftar dokumen
with tab_docs:
    st.subheader(f"Daftar Dokumen Sumber ({len(DOCUMENTS)} Dokumen Resmi)")
    st.caption(
        "Seluruh dokumen berikut telah diekstrak dan diindeks agar pencarian mencakup aturan universitas, "
        "fakultas, skripsi, tugas akhir, PKL/MBKM, hingga kalender akademik."
    )
    for doc in DOCUMENTS:
        doc_id = doc["doc_id"]
        total_p = max_pages_map.get(doc_id, 0)
        pdf_path = resolve_pdf_path(doc_id)
        with st.container(border=True):
            c1, c2, c3 = st.columns([4, 1, 1])
            with c1:
                st.markdown(f"**{doc['doc_title']}**")
                st.caption(f"ID: `{doc_id}` | Jumlah halaman terindeks: **{total_p}**")
            with c2:
                if st.button("📖 Baca Dokumen", key=f"doc_read_{doc_id}", use_container_width=True):
                    open_source_dialog(doc_id, 1)
            with c3:
                pdf_url = get_pdf_url(doc_id)
                if pdf_url:
                    st.link_button(
                        pdf_link_label(pdf_url),
                        pdf_url,
                        key=f"doc_url_{doc_id}",
                        use_container_width=True,
                    )
                elif pdf_path:
                    with open(pdf_path, "rb") as f:
                        st.download_button(
                            "⬇️ PDF",
                            data=f.read(),
                            file_name=Path(pdf_path).name,
                            mime="application/pdf",
                            key=f"doc_dl_{doc_id}",
                            use_container_width=True,
                        )
                else:
                    st.caption("Teks terindeks")

# ---------------------------------------------------------------- tab evaluasi
with tab_eval:
    st.subheader("Ringkasan Evaluasi")
    queries_path = EVAL_DIR / "queries.csv"
    q_count = len(pd.read_csv(queries_path)) if queries_path.exists() else 0
    path = EVAL_DIR / "hasil_evaluasi.csv"
    if path.exists():
        df = pd.read_csv(path)
        st.caption(f"Dievaluasi pada **{q_count} query uji** dan **{len(DOCUMENTS)} dokumen**.")
        st.dataframe(df, hide_index=True)
        chart_df = df.copy()
        chart_df["konfigurasi"] = chart_df.apply(config_label, axis=1)
        st.bar_chart(chart_df.set_index("konfigurasi")[["Success@1", "Success@3", "MRR"]])
        st.caption(
            "A/B = ukuran chunking | QE = query expansion. "
            "Metrik: Success@1, Success@3, dan MRR."
        )
    else:
        st.info("File data/eval/hasil_evaluasi.csv belum ada. Jalankan `python src/evaluate.py`.")

    per_query = EVAL_DIR / "hasil_per_query.csv"
    if per_query.exists():
        with st.expander(f"Hasil per query ({q_count} soal)"):
            st.dataframe(pd.read_csv(per_query), hide_index=True)

    st.divider()
    st.subheader("Masukan Pengguna (positive / negative error)")
    riwayat = st.session_state.get("chat", [])
    fb_pos = sum(1 for m in riwayat if m.get("feedback") == "positif")
    fb_neg = sum(1 for m in riwayat if m.get("feedback") == "negatif")
    st.caption(
        f"👍 Membantu (jawaban tepat): **{fb_pos}** | "
        f"👎 Tidak membantu (jawaban salah / positive error): **{fb_neg}**"
    )
    st.caption(
        "Pertanyaan yang tidak ketemu (negative error / false negative) ditampilkan "
        "di tab Tanya Jawab dengan saran kata kunci, bukan pesan error."
    )
