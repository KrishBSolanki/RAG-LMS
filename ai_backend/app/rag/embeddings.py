from sentence_transformers import SentenceTransformer

model = SentenceTransformer('all-MiniLM-L6-v2')

def create_embedding(text):
    return model.encode(text).tolist()

# Alias for new modules
def get_embedding(text: str):
    return create_embedding(text)
