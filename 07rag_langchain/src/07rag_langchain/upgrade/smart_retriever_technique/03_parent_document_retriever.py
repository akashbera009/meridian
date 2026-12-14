# Parent Document Retriever
# ---------------------------------------------------------------------------
# Idea: "small chunks for precise search, large chunks for context."
#   - CHILD chunks (small)  -> embedded + stored in Chroma -> used for SEARCH
#   - PARENT chunks (large) -> kept whole in a docstore     -> RETURNED to the LLM
# You search on the small children (accurate match), but the retriever hands
# back the large parent they came from (rich context).
#
# Embeddings: Ollama (local, free)      -> needs `ollama pull nomic-embed-text`
# Chat model: Anthropic Claude Haiku    -> needs ANTHROPIC_API_KEY in .env
#
# RUN
# uv run src/07rag_langchain/upgrade/chunking/03_parent_document_retriever.py

from pathlib import Path

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_chroma import Chroma
from langchain_core.stores import InMemoryStore
from langchain_classic.retrievers import ParentDocumentRetriever
from langchain_ollama import OllamaEmbeddings
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from dotenv import load_dotenv, find_dotenv
load_dotenv(find_dotenv())  # walk up to the nearest .env (project root has GROQ_API_KEY)


# load the long document (data, read it — don't import it)
LONG_DOC_TEXT = (
    Path(__file__).parent / "03_long_docuent.txt"
).read_text(encoding="utf-8")


def demo_parent_document_retriever():
    print("=" * 60)
    print("PARENT DOCUMENT RETRIEVER")
    print("Small chunks for precise search, large chunks for context")
    print("=" * 60)

    long_doc = Document(
        page_content=LONG_DOC_TEXT,
        metadata={"source": "03_long_docuent.txt"},
    )

    # Splitters — parent is big (context), child is small (precise search)
    parent_splitter = RecursiveCharacterTextSplitter(chunk_size=800, chunk_overlap=100)
    child_splitter = RecursiveCharacterTextSplitter(chunk_size=200, chunk_overlap=20)

    # Storage
    #   vectorstore holds the CHILD embeddings (what we search)
    #   docstore holds the full PARENT documents (what we return)
    embeddings = OllamaEmbeddings(model="nomic-embed-text")
    vectorstore = Chroma(
        collection_name="parent_child_demo",
        embedding_function=embeddings,
    )

    # store = InMemoryStore() is the docstore — the second of the two stores in the Parent Document Retriever, 
    # and it's where the big parent chunks live.
    '''A plain key→value store held in RAM. Keys are auto-generated IDs; 
        values are the full parent Document objects. 
        Think of it as a Python dict with a standard LangChain interface:'''
    store = InMemoryStore()

    # The retriever ties the two together and does the parent lookup for us
    retriever = ParentDocumentRetriever(
        vectorstore=vectorstore, # child chink | search 
        docstore=store, # parent chunk | lookup  
        child_splitter=child_splitter,
        parent_splitter=parent_splitter,
    )

    '''
    The flow at query time:
        1. Search runs in vectorstore → finds a child chunk. That child carries a metadata field pointing to its parent's ID.
        2. The retriever takes that parent ID and does store.mget([parent_id]) → pulls the full parent document out of InMemoryStore
    '''
    # add_documents: splits into parents -> children, embeds children,
    # stores parents in the docstore keyed by id
    retriever.add_documents([long_doc])
    print(f"\nStored {len(list(store.yield_keys()))} parent chunk(s), "
          f"searchable via their child chunks.\n")

    # -------------------------------------------------------------------
    # See the difference: for ONE query, show what SEARCH found (small child)
    # vs what the retriever RETURNS (large parent).
    # -------------------------------------------------------------------
    probe = "What is retrieval-augmented generation?"
    print("=" * 60)
    print(f"CHILD vs PARENT for query: {probe!r}")
    print("=" * 60)

    # hit the raw vectorstore -> the small CHILD chunk that actually matched
    child_docs = vectorstore.similarity_search(probe, k=1)
    print("\n--- Child chunk (what search found) ---")
    print(f"Length: {len(child_docs[0].page_content)} chars")
    print(child_docs[0].page_content)

    # hit the retriever -> the large PARENT chunk that gets handed to the LLM
    parent_docs = retriever.invoke(probe)
    print("\n--- Parent chunk (what's returned to the LLM) ---")
    print(f"Length: {len(parent_docs[0].page_content)} chars")
    print(parent_docs[0].page_content[:300] + " ...")
    print()

    # Chat model (Anthropic Haiku) + a simple RAG prompt
    llm = ChatGroq(model="openai/gpt-oss-20b")
    prompt = ChatPromptTemplate.from_template(
        """Answer the question using only the context below.
If the answer isn't in the context, say "I don't know".

Context:
{context}

Question: {question}
Answer:"""
    )
    answer_chain = prompt | llm | StrOutputParser()

    questions = [
        "What are the key components of an AI agent?",
        "Why does chunk size matter for RAG retrieval?",
        "How do agents stay coherent over long conversations?",
    ]

    for q in questions:
        # retrieval returns the LARGE parent chunks, not the small children
        parents = retriever.invoke(q)
        context = "\n\n".join(p.page_content for p in parents)

        answer = answer_chain.invoke({"context": context, "question": q})

        print("-" * 60)
        print(f"Q: {q}")
        print(f"   (retrieved {len(parents)} parent chunk(s), "
              f"{len(context)} chars of context)")
        print(f"A: {answer}\n")


if __name__ == "__main__":
    demo_parent_document_retriever()
