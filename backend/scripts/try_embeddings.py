import math

from app.services.embeddings import get_embeddings

SENTENCES = [
    ("A", "The cat sat on the mat."),
    ("B", "A kitten was resting on the rug."),
    ("C", "Stock markets fell sharply on Monday."),
    ("D", "The central bank raised interest rates."),
    ("E", "Demis Hassabis is the CEO of DeepMind."),
    ("F", "demus hasabis ceo and co-founder of deepmind"),
]
QUERY = "Who runs the AI lab called DeepMind?"


def cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    return dot / (norm_a * norm_b)


def main() -> None:
    embeddings = get_embeddings()
    vectors = embeddings.embed_documents([text for _, text in SENTENCES])
    query_vector = embeddings.embed_query(QUERY)

    print(f"Vectors: {len(vectors)}, dimensions each: {len(vectors[0])}")
    print(f"First 5 numbers of sentence A: {[round(x, 4) for x in vectors[0][:5]]}")
    print()

    labels = [label for label, _ in SENTENCES]
    print("       " + "  ".join(f"{label:>5}" for label in labels))
    for i, row_label in enumerate(labels):
        scores = "  ".join(
            f"{cosine(vectors[i], vectors[j]):5.2f}" for j in range(len(vectors))
        )
        print(f"  {row_label}    {scores}")

    print()
    print(f"Query: {QUERY}")
    ranked = sorted(
        (
            (cosine(query_vector, vector), label, text)
            for vector, (label, text) in zip(vectors, SENTENCES)
        ),
        reverse=True,
    )
    for score, label, text in ranked:
        print(f"  {score:.3f}  [{label}] {text}")


if __name__ == "__main__":
    main()