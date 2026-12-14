collection = client.create_collection(
    name = 'my_collection',
    metadata ={
        'hnsw:M': 16 , 
        'hnsw:construction_ef': 100 , 
        'hnsw:search_ef': 50
    } 
)