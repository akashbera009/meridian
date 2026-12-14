# Embeddings via the RAW SDK (OpenAI-compatible client), like client.embeddings.create(...)
#
# An "embedding" is the model's numeric representation of text. The API returns
# a response OBJECT (with .data, .model, .usage), and the actual vector lives at
# response.data[i].embedding.
#
# We use Google's OpenAI-COMPATIBLE endpoint, so the code looks exactly like the
# OpenAI SDK, but runs for free on your Google key (no OpenAI credits needed).
#
# RUN
# uv run src/07rag_langchain/utils/embedding.py

import os

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

# One client, pointed at Google's OpenAI-compatible base URL.
client = OpenAI(
    api_key=os.getenv("GENERAL_LEARN_KEY"),
    base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
)

MODEL = "gemini-embedding-001"


def embed_single_text():
    """Embed one string -> get back a response object, like client.embeddings.create."""
    text = "LangChain makes it easy to build apps with large language models."
    text = 'I'

    response = client.embeddings.create(model=MODEL, input=text)

    # The vector itself is here:
    embedding = response.data[0].embedding
    

    print(f"Text: {text}")
    print(f"Model: {response.model}")
    print(f"Dimensions: {len(embedding)}")
    print(f"total vector numbers: {len(embedding)}")
    print(f"First 10 numbers: {embedding[:10]}")


def embed_many_texts():
    """Pass a list to `input` to embed several texts in one call."""
    texts = [
        "Cats and dogs are popular pets.",
        "Python is a programming language.",
        "Kittens are baby cats.",
    ]

    response = client.embeddings.create(model=MODEL, input=texts)

    print(f"\nEmbedded {len(response.data)} texts:")
    for item, text in zip(response.data, texts):
        # item.index tells you which input this embedding belongs to
        print(f"  index {item.index}: {len(item.embedding)} dims  <-  {text}")


if __name__ == "__main__":
    embed_single_text()
    # embed_many_texts()
