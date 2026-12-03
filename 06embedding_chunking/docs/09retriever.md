# Retriever

A **retriever** wraps the whole search step into one call: give it a question, get
back the most relevant chunks. It hides the embed → score → top-K work behind a
single `retrieve()`.

## Tiny example

```python
from sentence_transformers import SentenceTransformer, util

model = SentenceTransformer("all-MiniLM-L6-v2")

chunks = [
    "Employees get 12 casual leaves per year.",
    "Sick leave needs a medical certificate after 2 days.",
    "The cafeteria is open 9 AM to 6 PM.",
]
chunk_vecs = model.encode(chunks)  # index once, reuse for every query

def retrieve(query, k=2):
    q_vec = model.encode(query)
    scores = util.cos_sim(q_vec, chunk_vecs)[0]
    ranked = sorted(zip(chunks, scores), key=lambda x: -x[1])
    return ranked[:k]

for chunk, score in retrieve("How many holidays can I take?"):
    print(f"{score:.2f}  {chunk}")

# 0.5x  Employees get 12 casual leaves per year.
# 0.2x  Sick leave needs a medical certificate after 2 days.
```

## Key idea

Embed the chunks **once**, then for each query only embed the query and rank. The
top-K chunks it returns are the context you feed to an LLM — the "R" in RAG.
