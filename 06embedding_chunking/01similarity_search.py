# uv run --with sentence-transformers python 01similarity_search.py
#
# First look at embeddings: turn text into vectors with sentence-transformers,
# then rank candidate chunks by how close their meaning is to a question.
#
# An embedding is just a list of numbers (a vector) that captures the meaning of a
# piece of text. Text that means similar things lands close together in that vector
# space, even when it shares no words. Ranking chunks against a question this way is
# the core idea behind semantic search and RAG.

from sentence_transformers import SentenceTransformer, util

# A small, fast, widely-used model. Free, runs on your laptop, 384-dim vectors.
# The first run downloads the weights (~90 MB) and caches them locally.
model = SentenceTransformer("all-MiniLM-L6-v2")

question = "How many holidays can I take?"
chunks = [
    "A year has 12 months.",
    "Employees are entitled to 12 casual leaves per year.",
    "Sick leave requires a medical certificate after 2 days.",
    "The office cafeteria is open from 9 AM to 6 PM.",
    "leave balance are credited at the end of each month.",
    "in festive seasson, one can take those as holiday leave"
]

# encode() turns text into vectors: one vector for the question, one per chunk.
q_vec = model.encode(question)
c_vecs = model.encode(chunks)
print(len(q_vec))  # 384

# cos_sim compares the question vector to every chunk vector.
# [0] pulls out the single row (we only have one question).
scores = util.cos_sim(q_vec, c_vecs)[0]

# Sort chunks by score, highest first, and print each.
for chunk, score in sorted(zip(chunks, scores), key=lambda x: -x[1]):
    print(f"{score:.2f}  {chunk}")

# Expected output (scores vary slightly by version):
#
# 384
# 0.5x  Employees are entitled to 12 casual leaves per year.
# 0.2x  Sick leave requires a medical certificate after 2 days.
# 0.0x  The office cafeteria is open from 9 AM to 6 PM.
#
# The "casual leaves" chunk wins even though it never says "holidays" -> the
# embedding matched meaning, not keywords. That ranked chunk is what you'd feed
# to an LLM as context in a RAG pipeline.
