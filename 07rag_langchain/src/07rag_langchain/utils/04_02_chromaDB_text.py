# uv add chromadb langchain-chroma

import chromadb 

# creates an ephemeral, in-memory database. When your script ends, everything is gone 
chroma_client = chromadb.Client()
collection = chroma_client.create_collection(name="personal_collection")

'''
import chromadb

# (a) LEARNING — in-memory, vanishes when the process exits (what you have now)
chroma_client = chromadb.Client()

# (b) LOCAL PERSISTENT — saves to disk, survives restarts
chroma_client = chromadb.PersistentClient(path="./chroma_db")

# (c) REMOTE SERVER — connect to a Chroma running on another machine/container
chroma_client = chromadb.HttpClient(host="your-server.com", port=8000)

# (d) CHROMA CLOUD — managed hosted service
chroma_client = chromadb.CloudClient(
    tenant="...", database="...", api_key="...",
)

'''

collection.add(
    documents=[
        "This is a document about machine learning",
        "This is another document about data science",
        "A third document about artificial intelligence"
    ],
    metadatas=[
        {"source": "test1"},
        {"source": "test2"},
        {"source": "test3"}
    ],
    ids=[
        "id1",
        "id2",
        "id3"
    ]
)

# a search always compares the query's embedding against the stored embeddings.
' So where did the embedding step go? Chroma does it automatically, internally'
results = collection.query(
    query_texts=[
        "This is a query about machine learning and data science"
    ],
    n_results=2
)

print(results)



