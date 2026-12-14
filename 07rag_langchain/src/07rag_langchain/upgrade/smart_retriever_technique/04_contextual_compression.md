# Contextual Compression — How It Works

short video : https://www.youtube.com/watch?v=X5NSYXAVyLQ

Three ways the retrievers in `04_contextual_compression.py` turn a query into the
context the LLM finally sees. All three share the **same base search** (Chroma +
Ollama embeddings, `k=4`); they differ in what happens to those 4 chunks next.

Observed on the demo query *"Why does chunk size matter for RAG retrieval?"*:

| Retriever | Docs returned | Chars | What it did |
|---|---|---|---|
| `base_retriever` | 4 | 1334 | nothing — raw chunks |
| `emb_compression_retriever` | 4 | 1334 | dropped nothing (threshold too low) |
| `llm_compression_retriever` | 2 | 346 | trimmed to the relevant sentences |

---

## 1. Smart compression — `LLMChainExtractor` (the main one)

An **LLM reads each retrieved chunk against the query** and extracts only the
sentences that actually answer it. Irrelevant chunks come back empty and are
dropped; relevant chunks are trimmed. One LLM call per chunk.

```mermaid
flowchart TD
    Q[" Query:<br/>'Why does chunk size matter?' "] --> BR

    subgraph BASE["Base retrieval (shared)"]
        BR["vectorstore.as_retriever(k=4)"] --> C1["chunk 1"]
        BR --> C2["chunk 2"]
        BR --> C3["chunk 3 (off-topic)"]
        BR --> C4["chunk 4 (off-topic)"]
    end

    C1 --> L1{{"LLM: keep only<br/>query-relevant sentences"}}
    C2 --> L2{{"LLM: keep only<br/>query-relevant sentences"}}
    C3 --> L3{{"LLM: keep only<br/>query-relevant sentences"}}
    C4 --> L4{{"LLM: keep only<br/>query-relevant sentences"}}

    L1 --> T1["trimmed sentences"]
    L2 --> T2["trimmed sentences"]
    L3 --> E3["(empty → dropped)"]
    L4 --> E4["(empty → dropped)"]

    T1 --> CTX["Compressed context<br/>2 docs · 346 chars"]
    T2 --> CTX
    CTX --> ANS["LLM answers from<br/>compressed context"]

    style CTX fill:#1f6f43,color:#fff
    style ANS fill:#1f4f8f,color:#fff
    style E3 fill:#6f1f1f,color:#fff
    style E4 fill:#6f1f1f,color:#fff
```

**Cost/benefit:** smartest (sentence-level, query-aware) but makes *k* extra LLM
calls before the answer call.

### Zoom in: what the LLM does to ONE chunk

The diagram above shows chunks being kept or dropped. This one zooms into a
single chunk to show the *trimming inside it* — the LLM keeps the sentence that
answers the query and discards the rest of the same chunk.

```mermaid
flowchart LR
    subgraph IN["chunk 1 — BEFORE (full chunk)"]
        direction TB
        S1["S1: 'RAG matters for agents because it<br/>grounds answers in real, up-to-date<br/>sources and reduces hallucination.'"]
        S2["S2: 'The quality of retrieval depends<br/>heavily on how documents are chunked:<br/>chunks that are too small lose context,<br/>while chunks that are too large dilute<br/>the search signal.'"]
    end

    IN --> JUDGE{{"LLM, given the query<br/>'Why does chunk size matter?'<br/>→ which sentences are relevant?"}}

    JUDGE -->|relevant| KEEP["KEEP S2"]
    JUDGE -->|not relevant| DROP["drop S1"]

    KEEP --> OUT["chunk 1 — AFTER (trimmed)<br/>'...chunks that are too small lose<br/>context, while chunks that are too<br/>large dilute the search signal.'"]

    style S2 fill:#1f6f43,color:#fff
    style KEEP fill:#1f6f43,color:#fff
    style OUT fill:#1f6f43,color:#fff
    style DROP fill:#6f1f1f,color:#fff
```

### Per-chunk timeline (the k extra LLM calls)

`LLMChainExtractor` runs **one LLM call per retrieved chunk**, in sequence,
*before* the final answer call. That is the real cost of smart compression.

```mermaid
sequenceDiagram
    participant R as Retriever
    participant V as Vector store
    participant L as LLM (extractor)
    participant A as LLM (answer)

    R->>V: similarity_search(query, k=4)
    V-->>R: chunk 1, 2, 3, 4

    R->>L: extract(chunk 1, query)
    L-->>R: trimmed sentences
    R->>L: extract(chunk 2, query)
    L-->>R: trimmed sentences
    R->>L: extract(chunk 3, query)
    L-->>R: "" (empty → dropped)
    R->>L: extract(chunk 4, query)
    L-->>R: "" (empty → dropped)

    Note over R: compressed context = 2 docs · 346 chars

    R->>A: answer(query, compressed context)
    A-->>R: final answer
```

---

## 2. Base retriever — no compression (the baseline)

Plain similarity search. Whatever the vector store returns goes straight to the
LLM, filler and all.

```mermaid
flowchart TD
    Q["Query"] --> BR["vectorstore.as_retriever(k=4)"]
    BR --> C1["chunk 1 (whole)"]
    BR --> C2["chunk 2 (whole)"]
    BR --> C3["chunk 3 (whole)"]
    BR --> C4["chunk 4 (whole)"]
    C1 --> CTX["Context<br/>4 docs · 1334 chars"]
    C2 --> CTX
    C3 --> CTX
    C4 --> CTX
    CTX --> ANS["LLM answers"]

    style CTX fill:#5a4a1f,color:#fff
    style ANS fill:#1f4f8f,color:#fff
```

**Trait:** cheapest (no extra calls), but noisiest — the LLM wades through filler.

---

## 3. `EmbeddingsFilter` — cheap, whole-chunk drop

Re-scores each chunk's embedding similarity to the query and **drops whole
chunks below a threshold**. No LLM call — just embeddings. It never trims *inside*
a chunk; it only keeps or removes.

```mermaid
flowchart TD
    Q["Query"] --> BR["vectorstore.as_retriever(k=4)"]
    BR --> C1["chunk 1"]
    BR --> C2["chunk 2"]
    BR --> C3["chunk 3"]
    BR --> C4["chunk 4"]

    C1 --> F1{"sim ≥ threshold?"}
    C2 --> F2{"sim ≥ threshold?"}
    C3 --> F3{"sim ≥ threshold?"}
    C4 --> F4{"sim ≥ threshold?"}

    F1 -->|keep| CTX["Context<br/>(surviving whole chunks)"]
    F2 -->|keep| CTX
    F3 -->|drop| X3["(removed)"]
    F4 -->|drop| X4["(removed)"]

    CTX --> ANS["LLM answers"]

    style CTX fill:#1f6f43,color:#fff
    style ANS fill:#1f4f8f,color:#fff
    style X3 fill:#6f1f1f,color:#fff
    style X4 fill:#6f1f1f,color:#fff
```

**Trait:** fast and free (no LLM), but coarse — whole-chunk only, and very
sensitive to `similarity_threshold`. In the demo run `0.3` was too low, so it
dropped nothing (4 docs, 1334 chars — identical to base). Raise it (≈`0.5`) to
make it actually prune.

---

## Summary

```mermaid
flowchart LR
    Q["Query"] --> S["Base search (k=4)"]
    S --> A["Base: keep all · cheapest · noisiest"]
    S --> B["EmbeddingsFilter: drop weak chunks · no LLM · coarse"]
    S --> C["LLMChainExtractor: trim to sentences · LLM per chunk · sharpest"]

    style A fill:#5a4a1f,color:#fff
    style B fill:#1f6f43,color:#fff
    style C fill:#1f4f8f,color:#fff
```

- **Base** → *more* text, no judgment.
- **EmbeddingsFilter** → fewer *chunks*, cheap, blunt.
- **LLMChainExtractor** → fewer *sentences*, smart, costs LLM calls.

A common production pattern chains them: `EmbeddingsFilter` first (cheaply drop
the obvious misses), then `LLMChainExtractor` (expensively trim the survivors).
