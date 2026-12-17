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
* Template jawaban terkurasi untuk pertanyaan yang sering melenceng (kalimat tetap diambil/diringkas dari halaman PDF tertentu, tanpa LLM/API saat runtime)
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

## Cara Jawaban Dibentuk (tanpa LLM/API)

1. `src/preprocess.py`: case folding → stopword → stemming **Sastrawi**.
2. `src/ranker.py`: inverted index → skor **TF-IDF / BM25** → filter lampiran & jenjang →
   koreksi typo ringan (`waisuda→wisuda`, `udisium→yudisium`) dan perluasan akronim aman.
3. `src/summarizer.py`: `summarize_results()` merangkai kalimat dari passage menjadi `lead`
   dan `steps` (buang nomor bullet, hilangkan duplikat, tebalkan angka/tanggal kunci).
4. Untuk pertanyaan yang sering melenceng, `_curated_answer()` memakai **template tetap**.
   Kalimatnya bukan karangan baru: semuanya diambil/diringkas dari halaman PDF yang
   disebutkan, dan setiap poin menyimpan `doc_id` + `page` untuk tombol sumber.
5. `app.py` → `format_summary_markdown()` menampilkan lead, daftar langkah, dan tombol
   pembuka halaman sumber dokumen.

Potongan kode yang bisa ditunjukkan:

```python
# src/summarizer.py — jalur utama
def summarize_results(query, results, pages_map=None, focus_sarjana=True, max_points=6):
    curated = _curated_answer(query)   # template terkurasi bila pola cocok
    if curated:
        return curated
    ...                                # jika tidak, rangkai kalimat ekstraktif biasa

# src/summarizer.py — contoh template (jumlah prodi FT)
if (any(w in q for w in ["prodi", "program studi"])
        and any(w in q for w in ["berapa", "jumlah", "banyak", "total"])
        and any(w in q for w in ["fakultas", "ft", "teknik"])):
    d = "pedoman_akademik_2025"
    return build(
        d, 86,
        "Fakultas Teknik UNJ saat ini memiliki 20 program studi: 1 Program Magister (S2), "
        "9 Sarjana Pendidikan (S1), 3 Ilmu Murni (S1), dan 7 Sarjana Terapan (D4).",
        [(d, 88, "Magister (S2): 1 program, yaitu Pendidikan Teknologi dan Kejuruan."), ...],
        [(d, 86), (d, 87), (d, 88)],
    )
```

`build()` mengisi `lead_source`, `steps` (masing-masing ber-`doc_id`/`page`), dan `sources`
sehingga semua kalimat tetap bisa diklik ke halaman asalnya.

## Hasil Evaluasi (30 query)

|Chunking|Model|Expansion|Success@1|Success@3|MRR|
|-|-|-|-|-|-|
|A|TF-IDF|Tidak|0.633|0.833|0.745|
|A|TF-IDF|Ya|0.300|0.633|0.472|
|A|BM25|Tidak|0.600|0.900|0.753|
|A|BM25|Ya|0.367|0.700|0.538|
|B|TF-IDF|Tidak|0.500|0.867|0.666|
|B|TF-IDF|Ya|0.300|0.667|0.477|
|B|BM25|Tidak|0.400|0.800|0.613|
|B|BM25|Ya|0.300|0.667|0.475|

Angka di atas dihasilkan oleh `python src/evaluate.py` setelah PDF Panduan Skripsi
diselaraskan dengan versi di folder Drive (perubahan kecil pada teks menyebabkan
Success@1 turun dari 0.633 ke 0.600 untuk A/BM25). Konfigurasi default aplikasi:
chunking **A**, **BM25**, expansion **OFF**, fokus S1 **ON**, sembunyikan lampiran **ON**.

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

Asisten AI (Claude) digunakan **saat pengembangan** untuk membantu menyusun kerangka `app.py`, README,
dan template jawaban terkurasi di `src/summarizer.py`. Seluruh kode dan template diperiksa serta diuji
oleh anggota tim. **Saat aplikasi berjalan tidak ada pemanggilan LLM maupun API eksternal**: jawaban
hanya berasal dari teks PDF, inverted index, dan aturan/template lokal. Sastrawi digunakan untuk
stemming bahasa Indonesia.



