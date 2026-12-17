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
        # Samakan dengan nama file di Google Drive.
        "filename": "Buku-Panduan-Skripsi-Sarjana-FT-2023-2.pdf",
        "alt_filenames": [
            "Buku-Panduan-Skripsi-Sarjana-FT-2023.pdf",
            "panduan_skripsi_ft_2023.pdf",
        ],
        "doc_title": "Buku Panduan Skripsi Sarjana FT 2023",
        "preserve_existing_pages": True,
    },
    {
        "doc_id": "pedoman_akademik_2025",
        # Samakan dengan nama file di Google Drive (isi teks identik dengan file compressed lama).
        "filename": "Buku Pedoman Akademik FT UNJ 2025.pdf",
        "alt_filenames": [
            "Buku-Pedoman-Akademik_FT-UNJ_2025_compressed.pdf",
            "pedoman_akademik_ft_2025.pdf",
        ],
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
        "alt_filenames": ["Juknis-Magang_PKL-MBKM-FT-2023.pdf"],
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

# Commit dari cabang kelompok memakai doc_id lama untuk Juknis. Alias ini
# menjaga kompatibilitas tanpa menduplikasi dokumen di indeks/evaluasi.
DOC_ID_ALIASES = {
    "juknis_magang_pkl-2023": "juknis_magang_mbkm_2023",
}


def canonical_doc_id(doc_or_id):
    """Samakan doc_id lama ke doc_id indeks saat ini."""
    if isinstance(doc_or_id, str):
        return DOC_ID_ALIASES.get(doc_or_id, doc_or_id)
    if isinstance(doc_or_id, dict):
        doc_id = doc_or_id.get("doc_id", "")
        return DOC_ID_ALIASES.get(doc_id, doc_id)
    return doc_or_id

# URL PDF publik (Google Drive). Diperlukan agar tombol "Baca/Unduh PDF"
# berjalan di Streamlit Cloud, karena file di data/raw/ tidak ikut di-commit.
# Folder bersama: https://drive.google.com/drive/folders/16Jk3vi5Tlp4u_01PxzNFU7ePQnwa6lYV?usp=sharing
PDF_FOLDER_URL = (
    "https://drive.google.com/drive/folders/"
    "16Jk3vi5Tlp4u_01PxzNFU7ePQnwa6lYV?usp=sharing"
)

# Entri yang tersedia langsung di folder memakai link file per dokumen.
# Pedoman TA dan SOP PKL STI memang belum ada di folder Drive, sehingga masih
# diarahkan ke folder. File Juknis yang dipakai adalah yang berisi Magang/PKL
# (bukan file "Juknis Magang PKL MBKM FT UNJ 2023.pdf" yang isinya AMSP).
PDF_URLS = {
    "buku_saku_2025": (
        "https://drive.google.com/file/d/"
        "1zfWcvR_d5cQceVlyepM8PGoS7u6PCo8n/view?usp=sharing"
    ),
    "panduan_skripsi_2023": (
        "https://drive.google.com/file/d/"
        "1bMu5a6FBzZmnvQUMh56NLor4MAjX3mhu/view?usp=sharing"
    ),
    "pedoman_akademik_2025": (
        "https://drive.google.com/file/d/"
        "1p7dZ-gVXZ2c7sa7sTB9Alu9yZ0OGNrAq/view?usp=sharing"
    ),
    "pedoman_ta_unj": PDF_FOLDER_URL,
    "pedoman_pkl_2025": (
        "https://drive.google.com/file/d/"
        "1HgdP71FFbx3Ewgx9OsYewml5RYbplYCc/view?usp=sharing"
    ),
    "juknis_magang_mbkm_2023": (
        "https://drive.google.com/file/d/"
        "1dOwhcQidQlMoNcNemy84rzR96Ic9sM_O/view?usp=sharing"
    ),
    "sop_pkl_sti_v4": PDF_FOLDER_URL,
    "kalender_akademik_2025_2026": (
        "https://drive.google.com/file/d/"
        "1HsKUiIqq6mtoDua38tIXjfYV_AfPzwmH/view?usp=sharing"
    ),
}

# Parameter Chunking Ukuran B (Jendela tetap 100-150 kata, overlap +-20%)
CHUNK_B_SIZE = 120
CHUNK_B_OVERLAP = 25


def get_doc_map():
    """Peta doc_id -> metadata dokumen (termasuk alias lama)."""
    peta = {d["doc_id"]: d for d in DOCUMENTS}
    for alias, canonical in DOC_ID_ALIASES.items():
        if canonical in peta:
            peta[alias] = peta[canonical]
    return peta


def resolve_pdf_path(doc_or_id):
    """Cari path PDF lokal di data/raw/ (mendukung alias & nama file alternatif)."""
    doc_id = canonical_doc_id(doc_or_id)
    doc = get_doc_map().get(doc_id) if isinstance(doc_or_id, str) else doc_or_id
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
    return PDF_URLS.get(canonical_doc_id(doc_or_id), "").strip()
