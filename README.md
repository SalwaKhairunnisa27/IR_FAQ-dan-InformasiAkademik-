# Pencarian FAQ & Informasi Akademik UNJ

Proyek akhir mata kuliah **Temu Kembali Informasi** (Prodi Sistem dan Teknologi Informasi, FT UNJ).
Sistem pencarian passage dari buku pedoman akademik, panduan skripsi/tugas akhir, dan pedoman PKL,
sehingga mahasiswa dapat menemukan jawaban beserta sumber dokumen, halaman, dan pasalnya.

## Fitur

* Pre-processing bahasa Indonesia (case folding, stopword, stemming Sastrawi)
* Inverted index buatan sendiri (`postings`, `df`, `doc_len`, `avgdl`)
* Dua model ranking: **TF-IDF** dan **BM25** (k1=1.5, b=0.75)
* Dua ukuran chunking: **A** (1.116 passage) dan **B** (2.060 passage)
* Query expansion sinonim istilah UNJ (opsional)
* Filter relevansi (fokus jenjang Sarjana S1 & penyembunyian halaman lampiran/template)
* Ringkasan jawaban ekstraktif lokal step-by-step beserta tautan pembuka halaman sumber dokumen
* Antarmuka Streamlit: hasil dengan nama dokumen, halaman, pasal, skor, dan highlight kata kunci
* Evaluasi 30 query (`Q01–Q30`): Success@1, Success@3, MRR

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
  ranker.py             # TF-IDF, BM25, filter relevansi, search()
  summarizer.py         # ringkasan ekstraktif lokal step-by-step
  evaluate.py           # evaluasi otomatis
  validate_queries.py   # validasi query uji
  config.py
data/
  passages/             # passages_A.jsonl, passages_B.jsonl
  index/                # index_A.pkl, index_B.pkl, stem_cache.json
  eval/                 # queries.csv (utama), queries_kelompok.csv (arsip), hasil_evaluasi.csv, hasil_per_query.csv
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
python src/extract.py    # ekstrak ulang PDF -> data/passages/pages.jsonl (--force untuk semua PDF)
python src/chunker.py    # generate ulang passages_A.jsonl & passages_B.jsonl
python src/index.py      # membangun ulang indeks dari data/passages/
python src/validate_queries.py  # cek ID gold passage & kesesuaian isi
python src/evaluate.py   # menjalankan evaluasi (hasil di data/eval/)
```

Setiap kali `chunker.py` diubah, jalankan `chunker.py` lalu `index.py` agar metadata
(`is_appendix`, `jenjang`, `pasal`) di indeks tidak tertinggal dari kode.

## Hasil Evaluasi (30 query)

|Chunking|Model|Expansion|Success@1|Success@3|MRR|
|-|-|-|-|-|-|
|A|TF-IDF|Tidak|0.667|0.833|0.767|
|A|TF-IDF|Ya|0.333|0.633|0.496|
|A|BM25|Tidak|0.633|0.900|0.770|
|A|BM25|Ya|0.367|0.733|0.554|
|B|TF-IDF|Tidak|0.533|0.867|0.694|
|B|TF-IDF|Ya|0.300|0.600|0.466|
|B|BM25|Tidak|0.400|0.833|0.622|
|B|BM25|Ya|0.300|0.633|0.472|

## Data

Delapan dokumen (1.014 halaman): Buku Saku Akademik dan Kemahasiswaan UNJ 2025/2026, Buku Panduan Skripsi Sarjana FT 2023,
Buku Pedoman Akademik FT UNJ 2025, Buku Pedoman Tugas Akhir UNJ, Pedoman PKL 2025,
Juknis Magang PKL MBKM FT UNJ 2023, SOP & Alur Praktek Kerja Lapangan Prodi STI UNJ, dan Kalender Akademik UNJ Tahun Akademik 2025/2026.
File PDF mentah tidak disertakan di repo (lihat `.gitignore`). Link baca/unduh publik ada di `PDF_URLS` (`src/config.py`).

Evaluasi utama memakai `data/eval/queries.csv` (30 pertanyaan dosen). Query tambahan dari cabang kelompok disimpan sebagai arsip di `data/eval/queries_kelompok.csv` dan tidak ikut dihitung agar metrik tetap sebanding. `doc_id` lama `juknis_magang_pkl-2023` dari cabang tersebut tetap dikenali lewat `DOC_ID_ALIASES`.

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



