from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_experimental.text_splitter import SemanticChunker
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings

from pathlib import Path
from dotenv import load_dotenv
load_dotenv()

# load the shared corpus from the .txt file (data, not an import)
AUTHENTICATION_GUIDE = (
    Path(__file__).parent / '00.SAMPLE_TXT.txt'
).read_text(encoding='utf-8')


def smart_chunker(
    text: str, 
    use_semantic: bool = True , 
    fallback_chunk_size: int = 500 
) -> list[str]:
    "Production chunking with sementic as primary recursive as fallback"

    embeddings  = HuggingFaceEmbeddings(
        model_name='sentence-transformers/all-MiniLM-L6-v2'
    )
    
    if use_semantic:
        try:
            chunker = SemanticChunker(
                embeddings,
                breakpoint_threshold_type='percentile',
                breakpoint_threshold_amount=90 # split at 90th percentile 
            )

            chunks = chunker.split_text(text)

            max_chunk_size = 2000
            if any(len(c) > max_chunk_size for c in chunks):
                return _recursive_fallback(text, fallback_chunk_size)
            
            return chunks

        except Exception as e : 
            print(f'sementic chunk failed: {e}, using fallback')
            return _recursive_fallback(text, fallback_chunk_size)

def _recursive_fallback(text, fallback_chunk_size):
    recursive_text_splitter =  RecursiveCharacterTextSplitter(
        chunk_size = fallback_chunk_size , 
        chunk_overlap = 50 ,
        separators=['\n\n' , '\n' , '. ' , ' ']
    )
    return recursive_text_splitter.split_text(text)

chunks  = smart_chunker(AUTHENTICATION_GUIDE, use_semantic=True)
print(f"created { len(chunks)} semantic chunks")