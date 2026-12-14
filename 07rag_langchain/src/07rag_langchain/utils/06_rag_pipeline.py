
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain.chat_models import init_chat_model

import tempfile
from dotenv import load_dotenv
load_dotenv()

from langchain_core.runnables import RunnablePassthrough, RunnableParallel


embedding_model = HuggingFaceEmbeddings(
    model_name="sentence-transformers/all-MiniLM-L6-v2"
)


KNOLDGE_BASE = """
LangChain is an open-source framework for building applications powered by
large language models (LLMs). It provides composable building blocks so you
can chain together models, prompts, retrievers, and tools.

A Document in LangChain holds two things: page_content (the text) and metadata
(a flat dict of simple values such as source, page, or topic). Metadata is set
at ingestion time and is later used for filtering and for citing sources.

Text splitters break large documents into smaller overlapping chunks. The
RecursiveCharacterTextSplitter tries a list of separators in order (paragraphs,
then lines, then words) so chunks stay semantically coherent. chunk_size caps
each chunk and chunk_overlap repeats some text across cuts to preserve context.

Embeddings turn text into fixed-length vectors so similar meanings sit close
together in vector space. The query and the stored chunks must be embedded with
the same model, or their vectors are not comparable.

A vector store such as Chroma stores those vectors and runs similarity search
to return the nearest chunks for a query. Retrieval-Augmented Generation (RAG)
retrieves relevant chunks and passes them to an LLM as context so the model
answers from your data instead of only its training.

Runnables are LangChain's composable units. RunnablePassthrough forwards input
unchanged, and RunnableParallel runs several runnables at once and collects
their outputs into a dict, which is how a RAG chain fetches context and the
original question side by side before the prompt step.
"""


def create_kb():
    '''create a vector space form knowldgebase'''

    splitter = RecursiveCharacterTextSplitter(
        chunk_size = 500 , chunk_overlap= 50 
    )
    doc = Document(
        page_content=KNOLDGE_BASE , 
        metadata = {"source" : "langchain_knowldge_base.md"}
    )
    chunks = splitter.split_documents([doc])

    vector_store = Chroma.from_documents(
        documents=chunks,
        embedding= embedding_model,
        persist_directory= tempfile.mkdtemp()
    )
    return vector_store

def demo_basic_rag():
    vector_store = create_kb()
    retriver= vector_store.as_retriever(
        search_type = 'similarity',
        search_kwargs= {"k":2}
    )

    llm = init_chat_model(
        model="openai/gpt-oss-20b",
        model_provider="groq",
        temperature = .2,
        streaming= False
    )

    # RAG prompt template 
    prompt = ChatPromptTemplate.from_template(
        """
        Answer the question based only on the following context 
        {context} 
        Question : {question}
        Answer: 

        Make sure to answer in concise manner, and if you don't know, just say "I don't know"
        """
    )

    # just for formatting document 
    def format_docs(docs):
        return "\n\n".join([doc.page_content for doc in docs])
    
    # RAG chain [LCEL — LangChain Expression Language)]
    rag_chain = (
        { "context" : retriver | format_docs , "question": RunnablePassthrough()}
        | prompt
        | llm 
        | StrOutputParser()
    )
    '''
        The | is just the pipe operator
        feed my output into the next thing. => run a, then pass its result to b
    '''


    questions = [
        "what is langchain? ",
        "Who created Langchain ",
        "what is langgraph used for ?"
    ]

    for q in questions: 
        ans = rag_chain.invoke(q)
        print(f"Q : {q}")
        print(f"ANS : {ans}\n\n")



if __name__ == '__main__' : 
    demo_basic_rag()