# Metadata Extraction

Metadata is the structured "data about the data" we pull out of a document before
embedding it. The body text goes to the embedding model; the metadata rides
alongside each chunk so we can **filter** ("only policies from 2024") and **tag**
results without re-reading the whole document.

## The document

A short 3-line snippet, the kind that becomes one chunk:

```
Leave Policy (v2.1) — updated 2024-03-15 by HR.
Employees are entitled to 12 casual leaves per year.
Questions? Email hr@company.com or call ext. 4521.
```

## The demo metadata

From those three lines we can derive:

```json
{
  "title": "Leave Policy",
  "version": "2.1",
  "updated": "2024-03-15",
  "author": "HR",
  "topic": "leave",
  "entities": {
    "email": "hr@company.com",
    "extension": "4521",
    "leave_days": 12,
    "leave_type": "casual"
  },
  "word_count": 24
}
```

## Where each field came from

| Field         | Source in the text                  | How                        |
|---------------|-------------------------------------|----------------------------|
| `title`       | "Leave Policy (v2.1)"               | text before `(`            |
| `version`     | "(v2.1)"                            | regex `v(\d+\.\d+)`        |
| `updated`     | "updated 2024-03-15"               | regex date `\d{4}-\d{2}-\d{2}` |
| `author`      | "by HR"                            | token after "by"           |
| `email`       | "hr@company.com"                   | email regex                |
| `extension`   | "ext. 4521"                        | regex `ext\.?\s*(\d+)`     |
| `leave_days`  | "12 casual leaves"                 | number before "leaves"     |
| `topic`       | derived                            | keyword → category         |
| `word_count`  | whole snippet                      | `len(text.split())`        |

## Why it matters

Stored next to the embedding, this metadata lets retrieval narrow the search
*before* ranking by similarity — e.g. "find leave chunks updated in 2024" — which
makes results faster and far more precise than vector search alone.
