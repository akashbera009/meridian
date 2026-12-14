# RAG over a PDF using the LangChain Chroma WRAPPER class.
#
# Flow:  load PDF  ->  split into chunks  ->  embed + store in Chroma  ->  query
#
# This uses langchain_chroma.Chroma (the wrapper), not the raw chromadb client.
# The wrapper's .from_documents() does the embedding + storing for you in one call.
#
# Embeddings are LOCAL (HuggingFace MiniLM): free, offline, no API key.
#
# RUN
# uv run src/07rag_langchain/utils/04_03_chromaDB_pdf.py

from pathlib import Path

from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma

PDF_PATH = Path(__file__).parent / "04_03_00_honeybees.pdf"


def main():
    # 1) LOAD — PyPDFLoader returns one Document per page
    loader = PyPDFLoader(str(PDF_PATH))
    pages = loader.load()
    print(f"Loaded {len(pages)} page(s) from the PDF.")

    # 2) SPLIT — break pages into smaller overlapping chunks.
    #    Smaller chunks = more precise retrieval. Overlap keeps context across cuts.
    splitter = RecursiveCharacterTextSplitter(chunk_size=300, chunk_overlap=50)
    chunks = splitter.split_documents(pages)
    print(f"Split into {len(chunks)} chunks.")

    # 3) EMBED + STORE — the wrapper embeds every chunk and stores it in Chroma.
    #    .from_documents does steps "embed each chunk" and "add to collection" together.
    embeddings = HuggingFaceEmbeddings(
        model_name="sentence-transformers/all-MiniLM-L6-v2"
    )
    db = Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        collection_name="honeybees",
        # persist_directory="./chroma_db",  # uncomment to save to disk instead of memory
    )

    # 4) QUERY — pass raw text; the wrapper embeds the query with the SAME model,
    #    then returns the nearest chunks. k = how many chunks to return.
    question = "How do honeybees tell each other where to find food?"
    results = db.similarity_search(question, k=2)

    print(f"\nQuestion: {question}\n")
    for i, doc in enumerate(results, start=1):
        print(f"--- Result {i} (page {doc.metadata.get('page')}) ---")
        print(doc.page_content.strip())
        print()


if __name__ == "__main__":
    main()
