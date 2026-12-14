from pathlib import Path

from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_experimental.text_splitter import SemanticChunker
from langchain_anthropic import ChatAnthropic
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.retrievers import BM25Retriever
from langchain_classic.retrievers import EnsembleRetriever

from dotenv import load_dotenv
load_dotenv()


embeddings = HuggingFaceEmbeddings(
    model_name='sentence-transformers/all-MiniLM-L6-v2'
)

# load the shared corpus from the .txt file (data, not an import)
AUTHENTICATION_GUIDE = (
    Path(__file__).parent / '00.SAMPLE_TXT.txt'
).read_text(encoding='utf-8')

# recursiv echunking 
recursive_text_splitter = RecursiveCharacterTextSplitter(
    chunk_size = 400 , 
    chunk_overlap = 50 ,
    separators=['\n\n' , '\n' , '. ' , ' ']
)

recursive_chunks = recursive_text_splitter.split_text(AUTHENTICATION_GUIDE)

print(f' recursive chunks : {len(recursive_chunks)}\n')
for i , chunk  in  enumerate(recursive_chunks):
    print(f'\n---{i+1}. chunk ({len(chunk)} char) ---')
    print(chunk[:100] + "..." if len(chunk) > 100 else chunk)


# sementic chunking 
sementic_chunker = SemanticChunker(
    embeddings, 
    breakpoint_threshold_type='percentile',
    breakpoint_threshold_amount=90 # split at 90th percentile 
)
# breakpoint_threshold ==> determines how different two consecutive pieces of text must be before the chunker creates a new chunk.
sementic_chunks = sementic_chunker.split_text(AUTHENTICATION_GUIDE)

print(f' Sementic chunks : {len(sementic_chunks)}\n')
for i , chunk  in  enumerate(sementic_chunks):
    print(f'\n---{i+1}. chunk ({len(chunk)} char) ---')
    print(chunk[:100] + "..." if len(chunk) > 100 else chunk)


# lets query 
queries = [
    # 1. CONTRAST query — the answer lives in "Authentication vs Authorization",
    #    which contrasts TWO concepts. Recursive (400 chars) likely splits the
    #    definition from the example; semantic keeps the whole contrast in one chunk.
    "What is the difference between authentication and authorization?",

    # 2. ENUMERATION/COMPLETENESS query — the answer is the full list of MFA
    #    factors (know / have / are). Recursive may cut the list mid-way at the
    #    char limit; semantic keeps the three factors together.
    "What are the different factors used in multi-factor authentication?",

    # 3. SINGLE-CONCEPT, SELF-CONTAINED query — JWT is one tight paragraph.
    #    Both methods should retrieve it well. This is your CONTROL: it shows where
    #    the two methods AGREE, so the differences on the others are meaningful.
    "How does a JSON Web Token work for authentication?",

    # 4. CROSS-SECTION / BOUNDARY query — 'token' appears in Token-Based auth, JWT,
    #    and OAuth, which sit in different sections. Tests how each method groups
    #    related-but-separated ideas; retrieval overlap/ordering will differ.
    "Which authentication methods rely on tokens instead of sending passwords each request?",
]

recursive_vector_store = Chroma.from_texts(
    recursive_chunks,
    embeddings,
    collection_name='recursive_chunks'
)

sementic_vector_store = Chroma.from_texts(
    sementic_chunks,
    embeddings,
    collection_name='sementic_chunks'
)


def compare_chunking(query, k=1):
    """Run one query against both stores and print the top result side by side."""
    rec = recursive_vector_store.similarity_search(query, k=k)
    sem = sementic_vector_store.similarity_search(query, k=k)

    col = 60  # width of each column

    def cell(text):
        # collapse newlines so the chunk fits on wrapped lines
        return ' '.join(text.split())

    print('\n' + '=' * (col * 2 + 3))
    print(f'QUERY: {query}')
    print('=' * (col * 2 + 3))
    print(f'{"RECURSIVE".center(col)} | {"SEMANTIC".center(col)}')
    print('-' * col + '-+-' + '-' * col)

    rec_text = cell(rec[0].page_content) if rec else '(no result)'
    sem_text = cell(sem[0].page_content) if sem else '(no result)'
    rec_len = len(rec[0].page_content) if rec else 0
    sem_len = len(sem[0].page_content) if sem else 0

    # wrap both columns to the same number of lines
    import textwrap
    rec_lines = textwrap.wrap(rec_text, col) or ['']
    sem_lines = textwrap.wrap(sem_text, col) or ['']
    for i in range(max(len(rec_lines), len(sem_lines))):
        left = rec_lines[i] if i < len(rec_lines) else ''
        right = sem_lines[i] if i < len(sem_lines) else ''
        print(f'{left:<{col}} | {right:<{col}}')

    print('-' * col + '-+-' + '-' * col)
    print(f'{f"chunk size: {rec_len} chars":<{col}} | {f"chunk size: {sem_len} chars":<{col}}')


def run_comparison():
    print(f'\nrecursive chunks: {len(recursive_chunks)}   |   '
          f'semantic chunks: {len(sementic_chunks)}')
    for q in queries:
        compare_chunking(q, k=1)


# if __name__ == '__main__':
    # run_comparison()


# sementic chunking shines for unstructured document 
# recursive chunking works better for structured documents . it preserves logical bounderies 