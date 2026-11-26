from app.services.chunking import Chunk
from app.services.vector_store import VectorStore

store = VectorStore(collection_name="scratch_demo")  # separate from the real collection
video_id = "demo_video_1"

if store.is_indexed(video_id):
    print("Found data from a previous run: persistence works.")
else:
    print("First run: adding 3 fake chunks.")
    chunks = [
        Chunk(
            chunk_id=f"{video_id}_{i:05d}",
            video_id=video_id,
            index=i,
            text=f"fake chunk number {i}",
            start=i * 60.0,
            end=i * 60.0 + 70.0,
        )
        for i in range(3)
    ]
    store.add_chunks(chunks, [[1, 0, 0], [0, 1, 0], [0, 0, 1]], "fake-3d")

print("Chunks stored:", store.count(video_id))
for hit in store.search(video_id, [0.9, 0.1, 0.0], k=2):
    print(f"  {hit.score:.3f}  [{hit.start:.0f}s -> {hit.end:.0f}s]  {hit.text}")