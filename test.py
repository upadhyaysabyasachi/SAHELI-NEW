from langchain_huggingface import HuggingFaceEmbeddings

#model_path = "laptop-excel/models/"
import os
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
EMBEDDING_MODEL = os.path.join(SCRIPT_DIR, "models", "biobert_git")
print(f"Using model from: {EMBEDDING_MODEL}")

embedder = HuggingFaceEmbeddings(
    model_name=EMBEDDING_MODEL,
    model_kwargs={'device': 'cpu'},
    encode_kwargs={'normalize_embeddings': False}
)

# Test embedding
test_text = "This is a test"
embedding = embedder.embed_query(test_text)
print(f"✅ Model loaded! Embedding dimension: {len(embedding)}")