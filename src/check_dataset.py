
import json
from collections import defaultdict
from pathlib import Path

DATASET = Path("data/passages/pages.jsonl")

total_halaman = 0
total_kosong = 0
statistik = defaultdict(lambda: {
    "halaman": 0,
    "kosong": 0,
    "karakter": 0
})

with open(DATASET, "r", encoding="utf-8") as file:
    for line in file:
        data = json.loads(line)

        nama = data["doc"]
        jumlah_karakter = data["chars"]

        total_halaman += 1
        statistik[nama]["halaman"] += 1
        statistik[nama]["karakter"] += jumlah_karakter

        if jumlah_karakter < 50:
            total_kosong += 1
            statistik[nama]["kosong"] += 1

print("=== HASIL PEMERIKSAAN DATASET ===")
print(f"Total halaman: {total_halaman}")
print(f"Halaman hampir kosong: {total_kosong}")
print(f"Halaman terbaca: {total_halaman - total_kosong}")

print("\n=== RINCIAN PER DOKUMEN ===")

for nama, data in statistik.items():
    print(f"\nDokumen: {nama}")
    print(f"Jumlah halaman: {data['halaman']}")
    print(f"Halaman hampir kosong: {data['kosong']}")
    print(f"Total karakter: {data['karakter']}")
