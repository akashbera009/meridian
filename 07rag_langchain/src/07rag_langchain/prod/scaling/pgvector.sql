-- pgvector - creating a HNSW index 
CREATE INDEX on documents 
USING hnsw (embedding vector_cosine_ops)
WITH (m = 16 , ef_construction = 64 )

-- At query time set ef_search 
SET hnsw.ef_search = 100 -- higher more accuracy and slower 

