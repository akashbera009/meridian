

from langchain_core.runnables import RunnablePassthrough
from langchain_groq import ChatGroq
from langchain_core.output_parsers import StrOutputParser
from langchain_ollama import OllamaEmbeddings
from langchain_chroma import Chroma
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.documents import Document

from dotenv import load_dotenv
load_dotenv()

# Sample knowledge base for demos
TECH_DOCS = [
    Document(
        page_content="Python is a high-level programming language known for its simple, readable syntax. It is widely used for web development, data analysis, automation, and machine learning.",
        metadata={"topic": "programming", "language": "python", "difficulty": "beginner", "source": "python_guide.md"},
    ),
    Document(
        page_content="JavaScript is the language of the web. It runs in browsers and, through Node.js, on servers. It powers interactive pages and frameworks like React and Vue.",
        metadata={"topic": "programming", "language": "javascript", "difficulty": "beginner", "source": "javascript_guide.md"},
    ),
    Document(
        page_content="Rust is a systems programming language focused on memory safety without a garbage collector. Its ownership and borrowing rules catch many bugs at compile time.",
        metadata={"topic": "programming", "language": "rust", "difficulty": "advanced", "source": "rust_guide.md"},
    ),
    Document(
        page_content="Machine learning is a subset of AI that enables systems to learn patterns from data instead of following hand-written rules. Common types are supervised, unsupervised, and reinforcement learning.",
        metadata={"topic": "ai", "subtopic": "machine_learning", "difficulty": "advanced", "source": "ml_basics.pdf"},
    ),
    Document(
        page_content="Deep learning uses neural networks with many layers to model complex patterns. It drives image recognition, speech recognition, and large language models, and usually needs GPUs to train.",
        metadata={"topic": "ai", "subtopic": "deep_learning", "difficulty": "advanced", "source": "deep_learning_notes.pdf"},
    ),
    Document(
        page_content="LangChain is a framework for building LLM applications. It provides building blocks such as prompts, chains, retrievers, and agents that can be composed with the pipe operator.",
        metadata={"topic": "ai", "subtopic": "llm_frameworks", "difficulty": "intermediate", "source": "langchain_docs.html"},
    ),
    Document(
        page_content="Retrieval-Augmented Generation (RAG) lets an LLM answer from your own data. Relevant chunks are fetched from a vector database and added to the prompt, which reduces hallucinations.",
        metadata={"topic": "ai", "subtopic": "rag", "difficulty": "intermediate", "source": "rag_handbook.pdf"},
    ),
    Document(
        page_content="Vector databases such as Chroma, Pinecone, and FAISS store embeddings and find the nearest neighbours of a query vector, enabling semantic search by meaning rather than keywords.",
        metadata={"topic": "databases", "subtopic": "vector_db", "difficulty": "intermediate", "source": "vector_db_overview.md"},
    ),
    Document(
        page_content="PostgreSQL is an open-source relational database. It stores data in tables, supports SQL queries, transactions, and indexes, and can handle vectors through the pgvector extension.",
        metadata={"topic": "databases", "subtopic": "relational", "difficulty": "intermediate", "source": "postgres_manual.pdf"},
    ),
    Document(
        page_content="Docker packages an application and its dependencies into a container so it runs the same on every machine. Kubernetes then schedules and scales those containers across a cluster.",
        metadata={"topic": "devops", "subtopic": "containers", "difficulty": "intermediate", "source": "docker_k8s_intro.md"},
    ),
]

embedding_model = OllamaEmbeddings(model="nomic-embed-text")

def create_kb():
    '''create a vector space form knowldgebase'''

    vector_store = Chroma.from_documents(
        documents=TECH_DOCS,
        embedding= embedding_model, 
        collection_name='rag_with_sources'
    )
    return vector_store


def demo_rag_with_sources():

    vector_store = create_kb()
    retriever = vector_store.as_retriever(search_kwargs= {'k': 3})
    llm = ChatGroq(model="openai/gpt-oss-20b")
    
    rag_prompt = ChatPromptTemplate.from_template(
        """Answer the question using only the context below.
        include which sources you used.
        If something is not in the context, do not mention it."

        Context:
        {context}

        Question: {question}
        Answer (include sources):"""
    )

    def format_doc_with_sources(docs):
        formatted = []
        for i, doc in enumerate(docs):
            source = doc.metadata.get('source' , 'unknown')
            formatted.append(f'{i+1}. {source}:\n {doc.page_content}')
        return "\n\n".join(formatted)

    rag_chain  = (
        {
            "context":retriever |format_doc_with_sources ,
            "question": RunnablePassthrough()
        }
        | rag_prompt
        | llm
        | StrOutputParser()
    )

    query = 'what tools can i use to build AI applications?'

    print(f'Rag with sources')
    answer = rag_chain.invoke(query)
    print(f'\nQuery: {query}')
    print(f'\nAnswer: {answer}')

    
if __name__ == "__main__":
    demo_rag_with_sources()