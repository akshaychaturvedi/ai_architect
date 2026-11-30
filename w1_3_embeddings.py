import numpy as np
from litellm import embedding

# search_query and search_document are added to give more more retrieval accuracy

query = "search_query: Customer delivery is blocked at the warehouse gate"

docs = [
    "Outbound shipment hold triggered in VL01N due to pricing or credit check failure.",
    "How to configure automatic payment run F110 for vendor bank transfers in FI.",
    "Goods receipt posting in MIGO requires an active purchase order in MM."
]
docs_prefix = [f'search_document: {doc}' for doc in docs]

query_embedding_response = embedding(
    model = "ollama/nomic-embed-text",
    input = [query]
)

query_embedding = query_embedding_response['data'][0]['embedding'] 

document_embedding_response = embedding(
    model = "ollama/nomic-embed-text",
    input = docs_prefix
)

document_embedding = document_embedding_response['data']

for i in range(0,len(document_embedding)):
    a = document_embedding[i]['embedding']
    b = query_embedding
    score = np.dot(a,b)/(np.linalg.norm(a) * np.linalg.norm(b))
    print('Similarity score: ',score)


