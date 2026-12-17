import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DIR = os.path.join(BASE_DIR, "data", "raw")
PASSAGES_DIR = os.path.join(BASE_DIR, "data", "passages")
EVAL_DIR = os.path.join(BASE_DIR, "data", "eval")

DOCUMENTS = [
    {
        "doc_id": "buku_saku_2025",
        "filename": "buku_saku_unj_2025.pdf",
        "doc_title": "Buku Saku Akademik dan Kemahasiswaan UNJ 2025/2026"
    },
    {
        "doc_id": "panduan_skripsi_2023",
        "filename": "panduan_skripsi_ft_2023.pdf",
        "doc_title": "Buku Panduan Skripsi Sarjana FT 2023"
    },
    {
        "doc_id": "pedoman_akademik_2025",
        "filename": "pedoman_akademik_ft_2025.pdf",
        "doc_title": "Buku Pedoman Akademik FT UNJ 2025"
    },
    {
        "doc_id": "pedoman_ta_unj",
        "filename": "pedoman_tugas_akhir_unj.pdf",
        "doc_title": "Buku Pedoman Tugas Akhir UNJ"
    },
    {
        "doc_id": "pedoman_pkl_2025",
        "filename": "pedoman_pkl_2025.pdf",
        "doc_title": "Pedoman PKL 2025"
    },
    {
        "doc_id": "juknis_magang_pkl-2023",
        "filename": "Juknis-Magang_PKL-MBKM-FT-2023.pdf",
        "doc_title": "Juknis Magang PKL MBKM FT 2023"
    }
]

# Parameter Chunking Ukuran B (Jendela tetap 100-150 kata, overlap +-20%)
CHUNK_B_SIZE = 120
CHUNK_B_OVERLAP = 25