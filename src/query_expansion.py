import re

SYNONYM_DICT: dict[str, list[str]] = {
    "krs": ["kartu rencana studi", "pengisian rencana studi"],
    "skripsi": ["tugas akhir", "karya akhir"],
    "tugas akhir": ["skripsi", "karya akhir"],
    "pkl": ["praktik kerja lapangan", "magang"],
    "magang": ["pkl", "praktik kerja lapangan"],
    "cuti": ["berhenti sementara", "non-aktif", "nonaktif", "cuti akademik"],
    "non-aktif": ["cuti", "nonaktif", "berhenti sementara"],
    "nonaktif": ["cuti", "non-aktif", "berhenti sementara"],
    "dosbing": ["dosen pembimbing", "dospem", "pembimbing akademik"],
    "dospem": ["dosen pembimbing", "dosbing", "pembimbing akademik"],
    "sidang": ["ujian", "seminar", "ujian skripsi", "ujian tugas akhir"],
    "syarat": ["prasyarat", "ketentuan", "kriteria", "persyaratan"],
    "yudisium": ["kelulusan", "wisuda"],
    "khs": ["kartu hasil studi", "transkrip nilai", "nilai semester"],
    "ukt": ["uang kuliah tunggal", "biaya pendidikan", "biaya kuliah"],
}


def expand_query(
    query: str,
    use_expansion: bool = True,
    synonym_dict: dict[str, list[str]] | None = None,
) -> str:
    if not query:
        return ""
    if not use_expansion:
        return query

    mapping = synonym_dict if synonym_dict is not None else SYNONYM_DICT
    lower_q = query.lower()
    expanded_terms: list[str] = []
    seen: set[str] = set()

    for key, synonyms in mapping.items():
        pattern = r"\b" + re.escape(key.lower()) + r"\b"
        if re.search(pattern, lower_q):
            for syn in synonyms:
                syn_clean = syn.strip()
                if syn_clean and syn_clean.lower() not in seen:
                    seen.add(syn_clean.lower())
                    expanded_terms.append(syn_clean)

    if not expanded_terms:
        return query

    return f"{query} " + " ".join(expanded_terms)


if __name__ == "__main__":
    test_q = "Bagaimana syarat cuti dan pengajuan KRS serta bimbingan dosbing?"
    print("Tanpa expansion :", expand_query(test_q, use_expansion=False))
    print("Dengan expansion:", expand_query(test_q, use_expansion=True))