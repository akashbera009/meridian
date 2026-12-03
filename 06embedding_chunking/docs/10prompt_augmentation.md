# Prompt Augmentation

Prompt augmentation is the **"A" in RAG**: take the chunks the retriever found and
stuff them into the prompt as context, so the LLM answers *from your data* instead
of from memory.

## Tiny example

```python
retrieved = [
    "Employees get 12 casual leaves per year.",
    "Sick leave needs a medical certificate after 2 days.",
]
question = "How many holidays can I take?"

context = "\n".join(f"- {c}" for c in retrieved)

prompt = f"""Answer the question using ONLY the context below.
If the answer isn't in the context, say you don't know.

Context:
{context}

Question: {question}
Answer:"""

print(prompt)
```

Resulting prompt sent to the LLM:

```
Answer the question using ONLY the context below.
If the answer isn't in the context, say you don't know.

Context:
- Employees get 12 casual leaves per year.
- Sick leave needs a medical certificate after 2 days.

Question: How many holidays can I take?
Answer:
```

The model now replies **"12 casual leaves per year"** — grounded in the retrieved
context, not guessed.

## Key idea

Retriever finds the chunks → you weave them into the prompt → the LLM answers.
"Answer using ONLY the context" plus "say you don't know" is what keeps it honest
and cuts hallucination.
