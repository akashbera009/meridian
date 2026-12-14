'''
HNSW INDEX TUNING IN CHROMA
===========================

The story
---------
Chroma doesn't compare your query with EVERY stored vector (too slow at scale).
It builds an HNSW graph (Hierarchical Navigable Small World):

    Layer 2:  A ─────────────── F                 (few points, long jumps)
    Layer 1:  A ──── C ──── F ──── H              (more points, medium jumps)
    Layer 0:  A─B─C─D─E─F─G─H─I─J  (all points)  (every point, short hops)

  - every vector is a point, linked to its nearest neighbours
  - search starts at the top layer, jumps close to the query, then drops
    a layer and refines, like map zoom: country -> city -> street

Three knobs control that graph:

  | knob (old metadata key)  | new config key   | meaning                                   | higher =                         |
  |--------------------------|------------------|-------------------------------------------|----------------------------------|
  | hnsw:M                   | max_neighbors    | links per point                           | better recall, more RAM          |
  | hnsw:construction_ef     | ef_construction  | candidates checked when INSERTING a point | better graph, slower ingestion   |
  | hnsw:search_ef           | ef_search        | candidates kept while SEARCHING           | more accurate, slower queries    |

  - max_neighbors / ef_construction are fixed when the collection is created
    (to change them you must rebuild the collection)
  - ef_search is the knob you tune most; keep it >= k

HNSW is APPROXIMATE: it can miss the true nearest neighbour.
We measure that with RECALL@k:
    recall = (how many of the TRUE top-k did HNSW return) / k
The "true" top-k comes from brute force (numpy compares against every vector).

What this file does
-------------------
Step 1: make N clustered random vectors (stand-in for chunk embeddings, no model needed)
Step 2: brute-force the true top-k for some queries  -> ground truth
Step 3: build one collection per setting in INDEX_SETTINGS
        (cheap graph ... high-quality graph, narrow ... wide search)
Step 4: query each, compare recall + build time + query time

RUN:
    uv run src/07rag_langchain/prod/scaling/01_vector_db_indexing.py
'''

import time

import numpy as np
import chromadb

# ---- Step 1: fake "chunk embeddings" ------------------------------------------
NUM_VECTORS = 20_000   # tiny datasets hide the difference; HNSW matters at scale
DIM = 128              # real models: 384 (MiniLM), 768 (nomic-embed-text)
NUM_QUERIES = 100
K = 10

rng = np.random.default_rng(42)
# Real embeddings form clusters (topics), so we fake 50 topic centres + noise
NUM_TOPICS = 50
centres = rng.normal(size=(NUM_TOPICS, DIM)).astype(np.float32)
vectors = centres[rng.integers(NUM_TOPICS, size=NUM_VECTORS)] \
    + 0.3 * rng.normal(size=(NUM_VECTORS, DIM)).astype(np.float32)
queries = centres[rng.integers(NUM_TOPICS, size=NUM_QUERIES)] \
    + 0.3 * rng.normal(size=(NUM_QUERIES, DIM)).astype(np.float32)
ids = [f"chunk_{i}" for i in range(NUM_VECTORS)]


# ---- Step 2: ground truth via brute force -------------------------------------
def brute_force_top_k(query, k=K):
    '''Compare the query with EVERY vector (exact, but O(N) per query).'''
    distances = ((vectors - query) ** 2).sum(axis=1)   # squared L2
    top = np.argpartition(distances, k)[:k]
    return {ids[i] for i in top}


true_top_k = [brute_force_top_k(q) for q in queries]


# ---- Step 3: one collection per HNSW setting -----------------------------------
client = chromadb.EphemeralClient()   # in-memory, nothing written to disk

#                 max_neighbors (M), ef_construction, ef_search
INDEX_SETTINGS = {
    "cheap":           (4,   10,  10),   # weak graph, minimal search
    "cheap_wide":      (4,   10, 200),   # same weak graph, search harder
    "chroma_default":  (16, 100,  10),   # Chroma defaults
    "your_snippet":    (16, 100,  50),   # the values from your snippet
    "high_quality":    (32, 200, 200),   # strong graph + wide search
}


def build_collection(name, m, ef_construction, ef_search):
    collection = client.create_collection(
        name=name,
        configuration={"hnsw": {
            "space": "l2",
            "max_neighbors": m,                  # hnsw:M
            "ef_construction": ef_construction,  # hnsw:construction_ef
            "ef_search": ef_search,              # hnsw:search_ef (keep >= K)
        }},
        # Older Chroma style (same idea, deprecated keys):
        # metadata={"hnsw:M": 16, "hnsw:construction_ef": 100, "hnsw:search_ef": 50}
    )
    start = time.perf_counter()
    batch = 5_000   # Chroma caps how many items one add() can take
    for i in range(0, NUM_VECTORS, batch):
        collection.add(ids=ids[i:i + batch], embeddings=vectors[i:i + batch])
    build_seconds = time.perf_counter() - start
    return collection, build_seconds


# ---- Step 4: measure recall@k + speed -----------------------------------------
def evaluate(collection):
    start = time.perf_counter()
    result = collection.query(query_embeddings=queries, n_results=K)
    query_ms = (time.perf_counter() - start) * 1000 / NUM_QUERIES

    hits = sum(len(set(found) & truth) for found, truth in zip(result["ids"], true_top_k))
    recall = hits / (NUM_QUERIES * K)
    return recall, query_ms


if __name__ == "__main__":
    print(f"{NUM_VECTORS:,} vectors x {DIM} dims, {NUM_QUERIES} queries, k={K}\n")
    print(f"{'index':<15} {'M':>3} {'ef_con':>7} {'ef_search':>10} "
          f"{'build(s)':>9} {'query(ms)':>10} {'recall@k':>9}")
    print("-" * 70)

    for name, (m, ef_con, ef_search) in INDEX_SETTINGS.items():
        collection, build_seconds = build_collection(name, m, ef_con, ef_search)
        recall, query_ms = evaluate(collection)
        print(f"{name:<15} {m:>3} {ef_con:>7} {ef_search:>10} "
              f"{build_seconds:>9.2f} {query_ms:>10.2f} {recall:>9.1%}")

    # NOTE: collection.modify(configuration={"hnsw": {"ef_search": ...}}) updates the
    # stored config, but in this Chroma version an index already loaded in memory
    # keeps the old value, so we build one collection per setting instead.
