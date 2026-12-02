# \# Pencarian FAQ \& Informasi Akademik UNJ

# 

# Proyek akhir mata kuliah \*\*Temu Kembali Informasi\*\* (Prodi Sistem dan Teknologi Informasi, FT UNJ).

# Sistem pencarian passage dari buku pedoman akademik, panduan skripsi/tugas akhir, dan pedoman PKL,

# sehingga mahasiswa dapat menemukan jawaban beserta sumber dokumen, halaman, dan pasalnya.

# 

# \## Fitur

# 

# \- Pre-processing bahasa Indonesia (case folding, stopword, stemming Sastrawi)

# \- Inverted index buatan sendiri (`postings`, `df`, `doc\_len`, `avgdl`)

# \- Dua model ranking: \*\*TF-IDF\*\* dan \*\*BM25\*\* (k1=1.5, b=0.75)

# \- Dua ukuran chunking: \*\*A\*\* (1.026 passage) dan \*\*B\*\* (1.948 passage)

# \- Query expansion sinonim istilah UNJ (opsional)

# \- Antarmuka Streamlit: hasil dengan nama dokumen, halaman, pasal, skor, dan highlight kata kunci

# \- Evaluasi 20-30 query: Success@1, Success@3, MRR

# 

# \## Struktur Repo

# 

# ```

# app.py                  # antarmuka Streamlit

# requirements.txt

# src/

# &#x20; extract.py            # ekstraksi \& pembersihan PDF

# &#x20; chunker.py            # chunking ukuran A \& B

# &#x20; preprocess.py         # preprocess\_text()

# &#x20; index.py              # membangun inverted index

# &#x20; query\_expansion.py    # kamus sinonim + expand\_query()

# &#x20; ranker.py             # TF-IDF, BM25, search()

# &#x20; evaluate.py           # evaluasi otomatis

# &#x20; validate\_queries.py   # validasi query uji

# &#x20; config.py

# data/

# &#x20; passages/             # passages\_A.jsonl, passages\_B.jsonl

# &#x20; index/                # index\_A.pkl, index\_B.pkl, stem\_cache.json

# &#x20; eval/                 # queries.csv, hasil\_evaluasi.csv, hasil\_per\_query.csv

# ```

# 

# \## Cara Menjalankan

# 

# 1\. Pastikan Python 3.10+ terpasang, lalu install dependensi:

# 

# &#x20;  ```

# &#x20;  pip install -r requirements.txt

# &#x20;  ```

# 

# 2\. Jalankan aplikasi dari root repo:

# 

# &#x20;  ```

# &#x20;  python -m streamlit run app.py

# &#x20;  ```

# 

# File indeks sudah disertakan di `data/index/`, jadi aplikasi bisa langsung dijalankan.

# 

# \### Opsional

# 

# ```

# python src/index.py      # membangun ulang indeks dari data/passages/

# python src/evaluate.py   # menjalankan evaluasi (hasil di data/eval/)

# ```

# 

# \## Hasil Evaluasi (20 query)

# 

# | Chunking | Model  | Expansion | Success@1 | Success@3 | MRR   |

# |----------|--------|-----------|-----------|-----------|-------|

# | A        | TF-IDF | Tidak     | 0.55      | 0.75      | 0.684 |

# | A        | TF-IDF | Ya        | 0.30      | 0.55      | 0.453 |

# | A        | BM25   | Tidak     | 0.50      | 0.85      | 0.684 |

# | A        | BM25   | Ya        | 0.30      | 0.60      | 0.478 |

# | B        | TF-IDF | Tidak     | 0.45      | 0.75      | 0.610 |

# | B        | TF-IDF | Ya        | 0.30      | 0.60      | 0.436 |

# | B        | BM25   | Tidak     | 0.40      | 0.70      | 0.569 |

# | B        | BM25   | Ya        | 0.30      | 0.60      | 0.441 |

# 

# (Perbarui tabel ini setelah query Q21-Q30 ditambahkan dan evaluasi dijalankan ulang.)

# 

# \## Data

# 

# Lima dokumen: Buku Saku Akademik dan Kemahasiswaan UNJ 2025/2026, Buku Panduan Skripsi Sarjana FT 2023,

# Buku Pedoman Akademik FT UNJ 2025, Buku Pedoman Tugas Akhir UNJ, dan Pedoman PKL 2025 (946 halaman).

# File PDF mentah tidak disertakan di repo (lihat `.gitignore`).

# 

# \## Tim dan Kontribusi

# 

# | Anggota | Kontribusi |

# |---------|------------|

# | Salwa Khairunnisa | Data pipeline, chunking, query uji dan ground truth |

# | Putri Aprilia | Pre-processing, inverted index, query expansion |

# | Rima | Ranking TF-IDF/BM25 dan evaluasi |

# | Rizkya | Integrasi repo, antarmuka Streamlit, README |

# 

# \## Penggunaan AI dan Sumber Luar

# 

# Isi bagian ini sesuai penggunaan alat AI oleh tim (misalnya: Claude digunakan untuk membantu menyusun

# kerangka `app.py` dan README). Sastrawi digunakan untuk stemming bahasa Indonesia.

