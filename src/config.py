import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DIR = os.path.join(BASE_DIR, "data", "raw")
PASSAGES_DIR = os.path.join(BASE_DIR, "data", "passages")
OCR_OVERRIDES_DIR = os.path.join(PASSAGES_DIR, "ocr_overrides")
EVAL_DIR = os.path.join(BASE_DIR, "data", "eval")

DOCUMENTS = [
    {
        "doc_id": "buku_saku_2025",
        "filename": "Buku Saku Akademik dan Kemahasiswaan UNJ_20252026.pdf",
        "alt_filenames": ["buku_saku_unj_2025.pdf"],
        "doc_title": "Buku Saku Akademik dan Kemahasiswaan UNJ 2025/2026",
        "preserve_existing_pages": True,
    },
    {
        "doc_id": "panduan_skripsi_2023",
        "filename": "Buku-Panduan-Skripsi-Sarjana-FT-2023.pdf",
        "alt_filenames": ["panduan_skripsi_ft_2023.pdf"],
        "doc_title": "Buku Panduan Skripsi Sarjana FT 2023",
        "preserve_existing_pages": True,
    },
    {
        "doc_id": "pedoman_akademik_2025",
        "filename": "Buku-Pedoman-Akademik_FT-UNJ_2025_compressed.pdf",
        "alt_filenames": ["pedoman_akademik_ft_2025.pdf"],
        "doc_title": "Buku Pedoman Akademik FT UNJ 2025",
        "preserve_existing_pages": True,
    },
    {
        "doc_id": "pedoman_ta_unj",
        "filename": "Buku-Pedoman-Tugas-Akhir-UNJ.pdf",
        "alt_filenames": ["pedoman_tugas_akhir_unj.pdf"],
        "doc_title": "Buku Pedoman Tugas Akhir UNJ",
        "preserve_existing_pages": True,
    },
    {
        "doc_id": "pedoman_pkl_2025",
        "filename": "Pedoman-PKL-2025.pdf",
        "alt_filenames": ["pedoman_pkl_2025.pdf"],
        "doc_title": "Pedoman PKL 2025",
        "preserve_existing_pages": True,
    },
    {
        "doc_id": "juknis_magang_mbkm_2023",
        "filename": "Juknis-Magang-PKL-MBKM-FT-2023.pdf",
        "alt_filenames": [],
        "doc_title": "Juknis Magang PKL MBKM FT UNJ 2023",
        "preserve_existing_pages": False,
    },
    {
        "doc_id": "sop_pkl_sti_v4",
        "filename": "STANDAR OPERASIONAL PROSEDUR DAN ALUR PRAKTEK KERJA LAPANGAN V4.pdf",
        "alt_filenames": [],
        "doc_title": "SOP & Alur Praktek Kerja Lapangan Prodi STI UNJ",
        "preserve_existing_pages": False,
    },
    {
        "doc_id": "kalender_akademik_2025_2026",
        "filename": "Kalender Akademik S123 2025-2026.pdf",
        "alt_filenames": [],
        "doc_title": "Kalender Akademik UNJ Tahun Akademik 2025/2026",
        "preserve_existing_pages": False,
    },
]

# URL PDF publik (GitHub Release / Google Drive / hosting kampus).
# Isi per doc_id agar tombol "Baca/Unduh PDF" juga berjalan di Streamlit Cloud,
# karena file di data/raw/ sengaja tidak ikut di-commit ke git.
PDF_URLS = {
    "buku_saku_2025": "",
    "panduan_skripsi_2023": "",
    "pedoman_akademik_2025": "",
    "pedoman_ta_unj": "",
    "pedoman_pkl_2025": "",
    "juknis_magang_mbkm_2023": "",
    "sop_pkl_sti_v4": "",
    "kalender_akademik_2025_2026": "",
}

# Parameter Chunking Ukuran B (Jendela tetap 100-150 kata, overlap +-20%)
CHUNK_B_SIZE = 120
CHUNK_B_OVERLAP = 25


def get_doc_map():
    """Peta doc_id -> metadata dokumen."""
    return {d["doc_id"]: d for d in DOCUMENTS}


def resolve_pdf_path(doc_or_id):
    """Cari path PDF lokal di data/raw/ (mendukung nama file utama & alternatif)."""
    doc = get_doc_map().get(doc_or_id) if isinstance(doc_or_id, str) else doc_or_id
    if not doc:
        return None
    candidates = [doc["filename"]] + list(doc.get("alt_filenames", []))
    for name in candidates:
        path = os.path.join(RAW_DIR, name)
        if os.path.exists(path):
            return path
    return None


def get_pdf_url(doc_or_id):
    """URL PDF publik untuk tombol baca/unduh di Streamlit Cloud."""
    doc_id = doc_or_id if isinstance(doc_or_id, str) else doc_or_id.get("doc_id", "")
    return PDF_URLS.get(doc_id, "").strip()
