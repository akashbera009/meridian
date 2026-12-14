

from pathlib import Path
from langchain_chroma import Chroma
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings

PDF_PATH = Path(__file__).parent / "04_03_00_honeybees.pdf"
embeddings = HuggingFaceEmbeddings(
    model_name="sentence-transformers/all-MiniLM-L6-v2"
)
def similarity_search_with_score():
    pages= PyPDFLoader(str(PDF_PATH)).load()
    chunks= RecursiveCharacterTextSplitter(
        chunk_size = 300 , 
        chunk_overlap= 50 
    ).split_documents(pages)
    vector_store =  Chroma.from_documents(
        documents=chunks,
        embedding= embeddings , 
        collection_name="honeybees",
    )

    query = 'how many bees are there is a hive'
    # results_with_score = vector_store.similarity_search_with_score(
    #     query,
    #     k=3
    # )
    # print(f'top 3 results for the query {query}\n')
    # for i, (doc, score) in enumerate(results_with_score):
    #     print(f"result {i+1} : {doc.page_content} [score : {score}] \n")


    normal__result = vector_store.similarity_search(
        query, k=3
    )
    print(f'results for normal query {query}\n')
    for i , doc in enumerate( normal__result):
         print(f"result {i+1} : {doc.page_content} [source : {doc.metadata['source']}] \n")


    print('\n\n\n')
    # # filtering 
    filter_criteria = {'sourec':'pdf'}
    filtered_result = vector_store.similarity_search(
        query, k=3,
        filter=filter_criteria
    )
    print(f'results with metadata filtered query {query}\n')
    for i , doc in enumerate(filtered_result):
         print(f"result {i+1} : {doc.page_content} [source : {doc.metadata['source']}] \n")


if __name__ == '__main__': 
    similarity_search_with_score()