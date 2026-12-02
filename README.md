# Pencarian FAQ & Informasi Akademik UNJ

Proyek akhir mata kuliah **Temu Kembali Informasi** (Prodi Sistem dan Teknologi Informasi, FT UNJ).
Sistem pencarian passage dari buku pedoman akademik, panduan skripsi/tugas akhir, dan pedoman PKL,
sehingga mahasiswa dapat menemukan jawaban beserta sumber dokumen, halaman, dan pasalnya.

## Fitur

* Pre-processing bahasa Indonesia (case folding, stopword, stemming Sastrawi)
* Inverted index buatan sendiri (`postings`, `df`, `doc_len`, `avgdl`)
* Dua model ranking: **TF-IDF** dan **BM25** (k1=1.5, b=0.75)
* Dua ukuran chunking: **A** (1.026 passage) dan **B** (1.948 passage)
* Query expansion sinonim istilah UNJ (opsional)
* Antarmuka Streamlit: hasil dengan nama dokumen, halaman, pasal, skor, dan highlight kata kunci
* Evaluasi 20-30 query: Success@1, Success@3, MRR

## Struktur Repo

```
app.py                  # antarmuka Streamlit
requirements.txt
src/
  extract.py            # ekstraksi & pembersihan PDF
  chunker.py            # chunking ukuran A & B
  preprocess.py         # preprocess_text()
  index.py              # membangun inverted index
  query_expansion.py    # kamus sinonim + expand_query()
  ranker.py             # TF-IDF, BM25, search()
  evaluate.py           # evaluasi otomatis
  validate_queries.py   # validasi query uji
  config.py
data/
  passages/             # passages_A.jsonl, passages_B.jsonl
  index/                # index_A.pkl, index_B.pkl, stem_cache.json
  eval/                 # queries.csv, hasil_evaluasi.csv, hasil_per_query.csv
```

## Cara Menjalankan

1. Pastikan Python 3.10+ terpasang, lalu install dependensi:

```
   pip install -r requirements.txt
   ```

2. Jalankan aplikasi dari root repo:

```
   streamlit run app.py
   ```

(Jika `streamlit` tidak dikenali: `python -m streamlit run app.py`)

File indeks sudah disertakan di `data/index/`, jadi aplikasi bisa langsung dijalankan.

### Opsional

```
python src/index.py      # membangun ulang indeks dari data/passages/
python src/evaluate.py   # menjalankan evaluasi (hasil di data/eval/)
```

## Hasil Evaluasi (20 query)

|Chunking|Model|Expansion|Success@1|Success@3|MRR|
|-|-|-|-|-|-|
|A|TF-IDF|Tidak|0.55|0.75|0.684|
|A|TF-IDF|Ya|0.30|0.55|0.453|
|A|BM25|Tidak|0.50|0.85|0.684|
|A|BM25|Ya|0.30|0.60|0.478|
|B|TF-IDF|Tidak|0.45|0.75|0.610|
|B|TF-IDF|Ya|0.30|0.60|0.436|
|B|BM25|Tidak|0.40|0.70|0.569|
|B|BM25|Ya|0.30|0.60|0.441|

(Perbarui tabel ini setelah query Q21-Q30 ditambahkan dan evaluasi dijalankan ulang.)

## Data

Lima dokumen: Buku Saku Akademik dan Kemahasiswaan UNJ 2025/2026, Buku Panduan Skripsi Sarjana FT 2023,
Buku Pedoman Akademik FT UNJ 2025, Buku Pedoman Tugas Akhir UNJ, dan Pedoman PKL 2025 (946 halaman).
File PDF mentah tidak disertakan di repo (lihat `.gitignore`).

## Tim dan Kontribusi

|Anggota|Kontribusi|
|-|-|
|Salwa Khairunnisa|Data pipeline, chunking, query uji dan ground truth|
|Putri Aprilia|Pre-processing, inverted index, query expansion|
|Rima|Ranking TF-IDF/BM25 dan evaluasi|
|Rizkya|Integrasi repo, antarmuka Streamlit, README|

## Penggunaan AI dan Sumber Luar

Claude (Anthropic) digunakan untuk membantu menyusun kerangka `app.py` dan README. Seluruh kode diperiksa
dan diuji oleh anggota tim. Sastrawi digunakan untuk stemming bahasa Indonesia.



