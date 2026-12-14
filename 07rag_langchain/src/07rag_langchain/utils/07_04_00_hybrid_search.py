from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.retrievers import BM25Retriever
from langchain_classic.retrievers import EnsembleRetriever

from langchain_core.documents import Document

from dotenv import load_dotenv
load_dotenv()



documents = [
    Document(
        page_content='Product SKU-7742X is our flagship router. It supports '
                     'gigabit speeds and advanced QoS features.',
        metadata={'type': 'product'}
    ),
    Document(
        page_content='For network connectivity issues, first check the '
                     'ethernet cable and router status lights.',
        metadata={'type': 'troubleshooting'}
    ),
    Document(
        page_content='Error code E_CONN_REFUSED indicates the server '
                     'rejected the connection. Check firewall settings.',
        metadata={'type': 'error'}
    ),
        Document(
        page_content='The authentication process requires valid credentials. '
                    'Use OAuth2 for secure API access.',
        metadata={'type': 'auth'}
    ),
    Document(
        page_content='Router configuration guide: Access the admin panel '
                    'at 192.168.1.1 to modify settings.',
        metadata={'type': 'config'}
    ),
    Document(
        page_content='WCAG 2.1 compliance requires all images to have '
                    'alt text and sufficient color contrast.',
        metadata={'type': 'compliance'}
    ),
]

embeddings = HuggingFaceEmbeddings(
    model_name='sentence-transformers/all-MiniLM-L6-v2'
)

vector_store = Chroma.from_documents(
    documents=documents,
    embedding=embeddings,
    collection_name='hybrid_search_test'
)

# normal vector retriever 
vector_retriever = vector_store.as_retriever(
    search_kwargs = {'k': 3 }
)

# BM25 retriever 
bm25_retriever = BM25Retriever.from_documents(
    documents = documents, 
    k = 3 
)
# bm25 doesn't support incremental update , have to re-built everytime with new document
'''
# ensemble retriever 
'''
ensemble_retriever  = EnsembleRetriever(
    retrievers = [bm25_retriever , vector_retriever],
    weights = [0.5 , 0.5]
)


# print(f'loaded {len(documents)} documents')

def test_query(query , name , retriever):
    '''Test a query and show result'''
    results = retriever.invoke(query)
    print(f'\n{name} - Query: "{query}"')
    for i , doc in enumerate(results[:3]):
        preview = doc.page_content[:80] + '...'
        print(f'{i+1}. {preview}')
    return results

# Test queries designed to challenge
test_queries = [
    'SKU-7742X specifications',
    'E_CONN_REFUSED error',
    'How do I authenticate?',
    'WCAG compliance',
    'router configuration'
]


def run_ensemble_search(queries=None):
    '''Run each test query through BM25, vector search, and the ensemble.'''
    queries = test_queries if queries is None else queries
    retrievers = [
        ('BM25', bm25_retriever),
        ('Vector', vector_retriever),
        ('Ensemble', ensemble_retriever),
    ]
    for query in queries:
        print(f'\n{"=" * 60}')
        print(f'Query: {query}')
        for name, retriever in retrievers:
            test_query(query, name, retriever)


if __name__ == '__main__':
    run_ensemble_search()