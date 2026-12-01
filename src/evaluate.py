import os
import pandas as pd

try:
    from src.ranker import search, BASE
except ImportError:
    from ranker import search, BASE

q = pd.read_csv(os.path.join(BASE, "data", "eval", "queries.csv"))

rows, detail = [], []
for chunk in ["A", "B"]:
    for model in ["tfidf", "bm25"]:
        for exp in [False, True]:
            s1 = s3 = mrr = 0
            for _, r in q.iterrows():
                gold = set(str(r[f"gold_passage_{chunk}"]).split(";"))
                hasil = search(r["pertanyaan"], chunk, model, exp, top_k=10)
                ranking = [h["passage_id"] for h in hasil]
                rank = next((i + 1 for i, p in enumerate(ranking) if p in gold), 0)
                s1 += rank == 1
                s3 += 1 <= rank <= 3
                mrr += 1 / rank if rank else 0
                detail.append({
                    "chunk": chunk, "model": model, "expansion": exp,
                    "query_id": r["query_id"], "rank_gold": rank,
                    "top1": ranking[0] if ranking else "",
                })
            n = len(q)
            rows.append({
                "chunk": chunk, "model": model, "expansion": exp,
                "Success@1": round(s1 / n, 3),
                "Success@3": round(s3 / n, 3),
                "MRR": round(mrr / n, 3),
            })

hasil_df = pd.DataFrame(rows)
print(hasil_df.to_string(index=False))
hasil_df.to_csv(os.path.join(BASE, "data", "eval", "hasil_evaluasi.csv"), index=False)
pd.DataFrame(detail).to_csv(os.path.join(BASE, "data", "eval", "hasil_per_query.csv"), index=False)
print("Tersimpan di data/eval/")