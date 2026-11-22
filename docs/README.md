# MERIDIAN

*field manual · vol. i*

A self-hosted study tracker for going from **React Native + Django (1 YOE)** to
**AI Engineer (GenAI / LLM applications) at 10–14 LPA**.

Weeks 0–3 ran Sep–Nov 2026 at 14h/week. From **Week 4 (23 Nov 2026)** the rest is
recompressed into **13 consecutive weeks at 20h/week**, closing **21 Feb 2027**.

> The display name lives in one place: `meta.title` in `data/index.json`. Change it there and the
> browser tab, header and shell prompt all follow. Rename the repo to match and nothing breaks.

Static site. No server, no database, no paid tools. Every learning resource linked in it is free.

```
 W0-W3          W04   W05 ─ W08        W09 ─ W12        W13 W14       W15 W16
 Sep-Nov 2026   Nov   Nov 30-Dec 27    Dec 28-Jan 24    Jan 25-Feb 7  Feb 8-21
 ───────────    ───   ─────────────    ─────────────    ───────────   ────────
 async          tool  retrieval        eval infra       docker        system
 FastAPI        loop  evals ← the      agents, MCP      live URL      design
 raw LLM APIs   SSE   resume line      guardrails       mobile app    reps
 ✓ done         ★v0   ★the table       ★Project B       ★Project A    close
                      rerank + judge   funnel opens →  → 3h/week ──→  → keeps going
```

**What was cut to make 13 weeks fit** — 4 weeks deleted outright, 9 merged:

| cut | from | to |
|---|---|---|
| the 3-week park + the re-entry week | 4 weeks | deleted — the break already happened |
| embeddings/chunking + vector search | 2 weeks | 1 week · W05, pgvector only, FAISS is a read |
| CI evals + observability | 2 weeks | 1 week · W09, Langfuse UI, no custom dashboard |
| LangGraph | 1 week | 4.5h inside W11 |
| Docker + deploy | 2 weeks | 1 week · W13, no image-size golf |
| streaming/caching + mobile ship | 2 weeks | 1 week · W14, semantic caching is a read |
| transformers + ML vocabulary + LoRA | 2 weeks | 6h inside W15, no Colab run |
| 2 dedicated interview-rep weeks | 2 weeks | a 3h/week funnel block from W10 |

**What was protected, deliberately**: retrieval evals got *more* time, not less (W06, 20h),
and the hand-rolled-before-the-framework order survives everywhere. Those two are the plan.

The deleted chapters are recoverable — `git show f72c590:docs/data/chapters/m7.json`.

## What it does

Open it and the top of the page is **tonight**: today's block of tasks, a timer, hours logged
today, and a row of dots for the days you showed up this week. Below that, the week. The header
says whether you're **on track** — planned hours expected by today vs hours actually ticked.
The gap-week handling (`"status": "gap"`, excluded from both sides of that sum) is still in the
code; no week uses it any more.

Every week ends in a **deliverable** with a link field. Paste the repo, commit, screenshot or live
URL, and the **notebook** view (⌕) turns those into a ship log — your portfolio index, built as a
side effect of doing the work. The **self-check** on each week has an answer box; from week 1, a
past one resurfaces in the tonight strip each day as spaced recall. The notebook also collects
every per-task note and answer, searchable.

The four ship-points — W04, W07, W12, W14 — are starred. Finishing a week or unlocking the next one
says so.

## Run it

```bash
python3 -m http.server 8000
# open http://localhost:8000
```

Opening `index.html` directly won't work — `file://` blocks `fetch`, so the roadmap JSON can't load.

## Deploy to GitHub Pages

```bash
git init && git add -A && git commit -m "meridian"
gh repo create meridian --public --source=. --push
# Settings → Pages → Source: deploy from branch `main`, folder `/ (root)`
```

Live at `https://<you>.github.io/meridian/`.

## How storage works

GitHub Pages is static — it can serve files but never write them. So the site splits its data in two,
and keeps the curriculum in one file per chapter:

```
data/
├── index.json           meta, principles, chapter order
├── chapters/
│   ├── m0.json          Boot        · W00
│   ├── m1.json          Foundation  · W01-W04
│   ├── m2.json          Retrieval   · W05-W08
│   ├── m3.json          Agents      · W09-W12
│   ├── m4.json          Ship        · W13-W14
│   └── m5.json          Close       · W15-W16
└── progress.json        ← the only file the site writes
```

| | what | where | who writes it |
|---|---|---|---|
| **curriculum** | weeks, tasks, links, code | `data/index.json` + `data/chapters/*.json` | you, via `git commit` |
| **progress** | checkboxes, notes, time logs | `localStorage` → `data/progress.json` | the site |

Chapters load in parallel at boot, so splitting them costs nothing at runtime and means editing
one month never touches another month's diff.

Writes hit `localStorage` instantly, so the site is fast and works offline. Four seconds after
you stop clicking, it commits a merged `data/progress.json` to the repo through the GitHub
Contents API. Open the site on your phone and it pulls that file back down.

Merging is **per-key, last-write-wins**: every checkbox and note carries its own timestamp, so
editing on your laptop and phone in the same day merges instead of one overwriting the other.

### Enabling sync

1. [Create a fine-grained token](https://github.com/settings/personal-access-tokens/new)
2. Repository access: **only this repo**. Permissions: **Contents → Read and write**. Nothing else.
3. Paste it into ⚙ in the site.

The token lives only in that browser's `localStorage` and is never written into the repo. Paste it
once per device. If you'd rather not use a token at all, **Export / Import JSON** in the same panel
does the same job manually.

## Editing the curriculum

Add a task, swap a resource, move a week — edit the chapter's JSON and commit. No build step.
To add a chapter, drop `data/chapters/m8.json` in and append `"m8"` to `chapters` in `index.json`.

```jsonc
{
  "id": "w07", "n": 7, "phase": "m2",
  "start": "2026-12-14", "end": "2026-12-20",
  "title": "RETRIEVAL EVALS — the differentiator week",
  "why":   "why this week exists at all",
  "hours": 20,
  "tasks":     [{ "id": "w07.1", "t": "task text", "h": 4, "d": 1, "dEnd": 2 }],
  "resources": [{ "type": "blog|video|doc|course|repo", "label": "...", "url": "..." }],
  "code":      [{ "lang": "python", "label": "...", "body": "..." }],
  "deliverable": "what exists at the end of the week",
  "checkpoint":  "the question you should be able to answer"
}
```

`h` is hours. `d` is the day the task starts on (`1`=Mon … `5`=Fri, `6`=Weekend) and `dEnd` is set
only when a task is too big for one evening, so the UI can show `MON–TUE` instead of pretending a
4-hour task fits in a 3-hour weeknight. Days are derived from `h` against a **3h × 5 nights + 5h
weekend** budget (20h/week, raised from 14h for the compressed run) — change an `h` and re-run the
day assignment, or just hand-edit `d`.

Tasks marked **DROP IF BEHIND** are the designated slack. There is no park week any more, so when
a week slips the scope gives and the date holds.

Weeks lock at 🔒 until the previous week is 60% done. It's a marker, not a gate — locked weeks
still open, and **unlock anyway** clears it.

## The two projects

**Project A — AI mobile app** (backend v0 week 4, v1 week 8, ships week 14). React Native front end, FastAPI + RAG backend,
deployed, live demo video. This is the differentiator: ML-bootcamp candidates cannot build this.

**Project B — agentic system with an eval harness** (ships week 12). Documented before/after
metrics table in the README, plus a red-team pass rate.

## The three things that decide the outcome

1. **Evals.** Everyone has a RAG chatbot. Almost nobody can say *"recall@5 went from 0.61 to 0.84
   after I added reranking."* That sentence beats any certificate. Weeks 6, 7, 8 and 9.
2. **Retrieval.** When an AI feature feels dumb it's the retriever, not the model. Diagnosing that
   is the core craft.
3. **Ship at work.** One AI feature at your current job puts *production* on your resume instead
   of *personal project*. Week 0 lists the candidate workflows; week 9 is the pitch.

## License

MIT for the code. The linked resources belong to their authors.
