'''
Step 1: question = "How do I stop my agent from looping forever?"

Step 2: llm rewrites it into 3 versions:
        q1 = "What limits prevent infinite loops in AI agents?"
        q2 = "How to set a max iteration count for an agent?"
        q3 = "What are termination conditions for agent loops?"

Step 3: chunk_retriever runs ONCE PER version (similarity search each time)
        q1 → [c3, c7, c2]
        q2 → [c7, c9, c4]
        q3 → [c9, c11, c3]

Step 4: merge + drop duplicates (unique union)
        → [c3, c7, c2, c9, c4, c11]   ← 6 unique chunks instead of 3

Step 5: those chunks → compressed_context → rag_chain → final_answer

'''

## Compared with what you already built
'''
Retriever	                                What it fixes	                                            LLM calls
ContextualCompressionRetriever (file 04)	Results contain noise, so it trims them	                    1 per chunk, after retrieval
ParentDocumentRetriever (file 03)	        Small chunks lack context, so it returns the parent	        0
MultiQueryRetriever (file 05)	            Results miss relevant chunks, so it searches more ways	    1, before retrieval
'''


from langchain_ollama import OllamaEmbeddings
from langchain_core.documents import Document
from langchain_chroma import Chroma
from langchain_groq import ChatGroq
from langchain_classic.retrievers import MultiQueryRetriever
import logging 

from dotenv import load_dotenv, find_dotenv
load_dotenv(find_dotenv())  # walk up to the nearest .env (project root has GROQ_API_KEY)
logging.basicConfig()
logging.getLogger('langchain_classic.retrievers.multi_query').setLevel(logging.INFO)

# Sample knowledge base for demos
TECH_DOCS = [
    Document(
        page_content="Python is a high-level programming language known for its simple, readable syntax. It is widely used for web development, data analysis, automation, and machine learning.",
        metadata={"topic": "programming", "language": "python", "difficulty": "beginner"},
    ),
    Document(
        page_content="JavaScript is the language of the web. It runs in browsers and, through Node.js, on servers. It powers interactive pages and frameworks like React and Vue.",
        metadata={"topic": "programming", "language": "javascript", "difficulty": "beginner"},
    ),
    Document(
        page_content="Rust is a systems programming language focused on memory safety without a garbage collector. Its ownership and borrowing rules catch many bugs at compile time.",
        metadata={"topic": "programming", "language": "rust", "difficulty": "advanced"},
    ),
    Document(
        page_content="Machine learning is a subset of AI that enables systems to learn patterns from data instead of following hand-written rules. Common types are supervised, unsupervised, and reinforcement learning.",
        metadata={"topic": "ai", "subtopic": "machine_learning", "difficulty": "advanced"},
    ),
    Document(
        page_content="Deep learning uses neural networks with many layers to model complex patterns. It drives image recognition, speech recognition, and large language models, and usually needs GPUs to train.",
        metadata={"topic": "ai", "subtopic": "deep_learning", "difficulty": "advanced"},
    ),
    Document(
        page_content="LangChain is a framework for building LLM applications. It provides building blocks such as prompts, chains, retrievers, and agents that can be composed with the pipe operator.",
        metadata={"topic": "ai", "subtopic": "llm_frameworks", "difficulty": "intermediate"},
    ),
    Document(
        page_content="Retrieval-Augmented Generation (RAG) lets an LLM answer from your own data. Relevant chunks are fetched from a vector database and added to the prompt, which reduces hallucinations.",
        metadata={"topic": "ai", "subtopic": "rag", "difficulty": "intermediate"},
    ),
    Document(
        page_content="Vector databases such as Chroma, Pinecone, and FAISS store embeddings and find the nearest neighbours of a query vector, enabling semantic search by meaning rather than keywords.",
        metadata={"topic": "databases", "subtopic": "vector_db", "difficulty": "intermediate"},
    ),
    Document(
        page_content="PostgreSQL is an open-source relational database. It stores data in tables, supports SQL queries, transactions, and indexes, and can handle vectors through the pgvector extension.",
        metadata={"topic": "databases", "subtopic": "relational", "difficulty": "intermediate"},
    ),
    Document(
        page_content="Docker packages an application and its dependencies into a container so it runs the same on every machine. Kubernetes then schedules and scales those containers across a cluster.",
        metadata={"topic": "devops", "subtopic": "containers", "difficulty": "intermediate"},
    ),
]

embedding_model = OllamaEmbeddings(model="nomic-embed-text")

def create_base_vector():
    return Chroma.from_documents(
        documents=TECH_DOCS,
        embedding=embedding_model,
        collection_name="multiquery_demo",
    )

def demo_multi_query_retriever():
    '''Multiple query generates multiple perspective '''
    print("=" * 60)
    print("MULTI QUERY RETRIEVER")
    print("=" * 60)

    vector_store = create_base_vector()
    llm = ChatGroq(model="openai/gpt-oss-20b")
    base_retriever = vector_store.as_retriever(search_kwargs={"k": 4})

    # main multiquery retriever
    retriever = MultiQueryRetriever.from_llm(
        retriever = base_retriever , 
        llm = llm 
    )

    query = 'what tools can i use to build AI applications?' 

    print(f'\nOriginal query {query}')
    print(f'\n The retriever will generate multiple query version ')
    print(f'Check info log above for generated queries \n')

    # Retrieve Documents
    docs = retriever.invoke(query)
    print(f'Retrieved {len(docs)} unique documents')
    for i, doc in enumerate(docs):
        print(
            f"\n{i+1}. [{doc.metadata.get('topic' , 'NA')}] {doc.page_content[:100]}"
        )

if __name__ == "__main__":
    demo_multi_query_retriever()
