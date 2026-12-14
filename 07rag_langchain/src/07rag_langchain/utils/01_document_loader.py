#PyPDFLoader
#PyMuPDFLoader
#UnstructuredLoaderPDF

#TextLoader

#DirectoryLoader

#WebBaseLoader

#UnstructuredLoader

# RUN 
# uv run src/07rag_langchain/utils/document_loader.py

import os
import tempfile
from pathlib import Path

from  langchain_community.document_loaders import (TextLoader , PyPDFLoader)

from dotenv import load_dotenv
load_dotenv()

def load_text_file():
    with tempfile.NamedTemporaryFile(delete=False, suffix='.txt') as temp_file:
        temp_file.write(b"Hello, this is a text fule \n This file is used to load text for \n my learnings ")
        temp_file.flush()  # push the buffered bytes to disk so TextLoader can read them
        temp_file_path  = temp_file.name

        try:
            loader = TextLoader(temp_file_path)
            docuemnts = loader.load()

            print('entire docuemnt ' , docuemnts)
            # print the loader document 
            print('docs are \n')
            for doc in docuemnts:
                print(doc.page_content)
        finally:
            os.remove(temp_file_path)

def  load_pdf_file():
    pdf_file_path = Path(__file__).parent / '01_01_sample-local-pdf.pdf'
    loader = PyPDFLoader(str(pdf_file_path))
    documents = loader.load()

    print('entire docuemnt ' , documents)

    print("chunks are\n")
    for i, doc in enumerate(documents):
        print(f"document {i+1} content preview:{doc.page_content[:100]}")
        print(f"metadata : {doc.metadata}")

if __name__ == "__main__":
    # load_text_file()
    load_pdf_file()