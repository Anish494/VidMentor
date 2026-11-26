import logging

from app.services.embeddings import embed_documents_batched

logging.basicConfig(level=logging.INFO, format="%(message)s")

texts = [
    "The cat sat on the mat.",
    "Stock markets fell sharply on Monday.",
    "AlphaFold predicts protein structures.",
    "I love making pasta from scratch.",
    "Gradient descent minimizes a loss function.",
]

vectors = embed_documents_batched(texts, batch_size=2, pause_seconds=2)

print("texts:", len(texts))
print("vectors:", len(vectors))
print("dimensions:", len(vectors[0]))