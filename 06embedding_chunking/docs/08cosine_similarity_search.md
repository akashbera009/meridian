### search out the `top-K` document from the vector DB  by `cosine-similarity`

Once documents are embedded and stored in a vector DB, "search" means: embed the
query, compare it to every stored vector with cosine similarity, and return the
**K closest** ones. Retrieval is just ranking by angle.

formula
```
                 q · d
cos(q, d) = ─────────────
             ‖q‖ · ‖d‖
```

- **q · d** — dot product of the query vector and a document vector.
- **‖q‖**, **‖d‖** — their magnitudes, `sqrt(x₁² + x₂² + …)`.
- Result runs from **-1** (opposite) through **0** (unrelated) to **1** (identical meaning).

## The top-K flow

```
query ──embed──> q_vec
                   │
                   ▼
   ┌──────────── vector DB ────────────┐
   │  d1_vec   d2_vec   d3_vec   ...    │
   └───────────────────────────────────┘
                   │
       cos(q_vec, each d_vec)
                   │
            sort by score ↓
                   │
          take the first K  ──> results
```

1. **Embed the query** into the same vector space as the stored documents.
2. **Score** it against every document vector with cosine similarity.
3. **Sort** descending (highest similarity first).
4. **Take the top K** — the K most relevant documents.

## A worked example (K = 2)

Query and three stored docs, as tiny vectors:

```
q  = [1, 0, 1]
d1 = [1, 0, 1]      # same direction as q
d2 = [0, 1, 1]
d3 = [1, 1, 0]
```

Score each against `q`:

```
cos(q, d1) = (1+0+1) / (sqrt(2)·sqrt(2)) = 2 / 2 = 1.00
cos(q, d2) = (0+0+1) / (sqrt(2)·sqrt(2)) = 1 / 2 = 0.50
cos(q, d3) = (1+0+0) / (sqrt(2)·sqrt(2)) = 1 / 2 = 0.50
```

Sorted: `d1 (1.00) > d2 (0.50) = d3 (0.50)`.
With **K = 2**, retrieval returns `[d1, d2]` — the two closest documents.

## In code

```python
import numpy as np

def cos_sim(a, b):
    return a.dot(b) / (np.linalg.norm(a) * np.linalg.norm(b))

q  = np.array([1, 0, 1])
db = {
    "d1": np.array([1, 0, 1]),
    "d2": np.array([0, 1, 1]),
    "d3": np.array([1, 1, 0]),
}

K = 2
scored = sorted(db.items(), key=lambda kv: cos_sim(q, kv[1]), reverse=True)
for name, vec in scored[:K]:
    print(f"{cos_sim(q, vec):.2f}  {name}")

# 1.00  d1
# 0.50  d2
```

## Why it matters

A real vector DB (FAISS, Chroma, pgvector, Pinecone) does exactly this at scale,
with indexes that avoid scanning every vector. The top-K chunks it returns are
what you hand to an LLM as context — so the quality of this search sets the ceiling
on the quality of the whole RAG answer.
