'''
CONTEXTUAL COMPRESSION: the story
=================================

  question -> chunk_retriever -> whole chunks -> sentence_extractor -> trimmed_chunks -> LLM

Step 1. We start with one long text, RAW_TEXT (read from 03_long_docuent.txt).

Step 2. We cut RAW_TEXT into small pieces (chunk_texts) and wrap each piece in a
        Document (chunk_docs). This is where the CHUNKING happens.

Step 3. embedding_model turns every chunk into a vector, and vector_db (Chroma)
        stores them. This is where EMBEDDING + STORING happens.

Step 4. chunk_retriever is our way to search vector_db: give it a question and it
        returns the top 4 most similar WHOLE chunks (filler included).

Step 5. We create one llm and use it to build sentence_extractor. Its job: read a
        chunk together with the question and keep ONLY the sentences that answer
        it. A chunk with nothing relevant comes back empty and is dropped.

Step 6. smart_retriever = ContextualCompressionRetriever(chunk_retriever + sentence_extractor).
        Building it runs nothing yet; it just wires "search" and "trim" together.

Step 7. trimmed_chunks = smart_retriever.invoke(question)
        THIS line does all the work: 1 search (4 chunks) + 4 extractor LLM calls.

Step 8. The RAG part: we join trimmed_chunks into one string (compressed_context),
        and rag_chain (rag_prompt -> llm -> parser) answers from it -> final_answer.

        Tan tan na: compressed context goes into the RAG chain.

Side-by-side for comparison (printed, but NOT used for the final answer):
  - chunk_retriever     -> whole chunks, no compression (baseline)
  - filtered_retriever  -> similarity_filter drops whole chunks below a
                           similarity score (cheap, no LLM, never trims inside)

Embeddings: Ollama (local, free) -> needs `ollama pull nomic-embed-text`
Chat model: Groq gpt-oss-20b      -> needs GROQ_API_KEY in the project-root .env

RUN
uv run src/07rag_langchain/upgrade/chunking/04_contextual_compression.py
'''

from pathlib import Path

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_chroma import Chroma
from langchain_ollama import OllamaEmbeddings
from langchain_groq import ChatGroq
from langchain_classic.retrievers import ContextualCompressionRetriever
from langchain_classic.retrievers.document_compressors import (
    LLMChainExtractor,
    EmbeddingsFilter,
)
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from dotenv import load_dotenv, find_dotenv
load_dotenv(find_dotenv())  # walk up to the nearest .env (project root has GROQ_API_KEY)


# Step 1: the raw long text (data, so we read it instead of importing it)
RAW_TEXT = (
    Path(__file__).parent / "03_long_docuent.txt"
).read_text(encoding="utf-8")


def show(label, chunks):
    """Print how many chunks a retriever returned and how much text that is."""
    total_chars = sum(len(chunk.page_content) for chunk in chunks)
    print(f"\n--- {label}: {len(chunks)} chunk(s), {total_chars} chars total ---")
    for i, chunk in enumerate(chunks, 1):
        preview = ' '.join(chunk.page_content.split())[:160]
        print(f"  [{i}] {preview} ...")


def demo_contextual_compression():
    print("=" * 60)
    print("CONTEXTUAL COMPRESSION")
    print("Trim retrieved chunks down to what the question actually needs")
    print("=" * 60)

    # Step 2: CHUNKING. Cut RAW_TEXT into ~400-char pieces, wrap each in a Document
    chunk_texts = RecursiveCharacterTextSplitter(
        chunk_size=400, chunk_overlap=50
    ).split_text(RAW_TEXT)
    chunk_docs = [
        Document(page_content=text, metadata={"source": "03_long_docuent.txt"})
        for text in chunk_texts
    ]

    # Step 3: EMBEDDING + STORING. Every chunk becomes a vector inside Chroma
    embedding_model = OllamaEmbeddings(model="nomic-embed-text")
    vector_db = Chroma.from_documents(
        chunk_docs,
        embedding=embedding_model,
        collection_name="compression_demo",
    )

    # Step 4: SEARCH. Question in -> top 4 most similar WHOLE chunks out
    chunk_retriever = vector_db.as_retriever(search_kwargs={"k": 4})

    # (comparison only) cheap filter: drop whole chunks whose similarity score
    # to the question is below the threshold. No LLM, never trims inside a chunk.
    similarity_filter = EmbeddingsFilter(
        embeddings=embedding_model, similarity_threshold=0.3
    )
    filtered_retriever = ContextualCompressionRetriever(
        base_compressor=similarity_filter,
        base_retriever=chunk_retriever,
    )

    # Step 5: one llm, reused twice: by the extractor (Step 7) and by rag_chain (Step 8).
    # sentence_extractor keeps only the question-relevant sentences of each chunk.
    llm = ChatGroq(model="openai/gpt-oss-20b")
    sentence_extractor = LLMChainExtractor.from_llm(llm)

    # Step 6: wire "search" + "trim" together. Nothing runs yet.
    smart_retriever = ContextualCompressionRetriever(
        base_compressor=sentence_extractor,  # trims
        base_retriever=chunk_retriever,      # searches
    )

    question = "Why does chunk size matter for RAG retrieval?"
    print(f"\nQUESTION: {question}")

    # (comparison only) what the other two retrievers would hand to the LLM
    show("chunk_retriever (whole chunks)", chunk_retriever.invoke(question))
    show("filtered_retriever (weak chunks dropped)", filtered_retriever.invoke(question))

    # Step 7: ALL the work happens here: 1 search + 1 extractor LLM call per chunk
    trimmed_chunks = smart_retriever.invoke(question)
    show("smart_retriever (sentences trimmed)", trimmed_chunks)

    # Step 8: RAG. Join the trimmed chunks into one string, then prompt -> llm -> parser
    rag_prompt = ChatPromptTemplate.from_template(
        """Answer the question using only the context below.
        If the answer isn't in the context, say "I don't know".

        Context:
        {context}

        Question: {question}
        Answer:"""
    )
    rag_chain = rag_prompt | llm | StrOutputParser()

    compressed_context = "\n\n".join(chunk.page_content for chunk in trimmed_chunks)
    final_answer = rag_chain.invoke({"context": compressed_context, "question": question})

    print("\n" + "=" * 60)
    print(f"FINAL ANSWER (from compressed_context):\n{final_answer}")


if __name__ == "__main__":
    demo_contextual_compression()
