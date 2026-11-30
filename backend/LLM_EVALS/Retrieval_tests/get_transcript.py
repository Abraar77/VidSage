from app.services.vector_store import vector_store

collection=vector_store._collection


stored=collection.get(
    where={"video_id":"1FurWDiK9A4"},
    include=["documents"]
)


for doc_id,content in zip(stored["ids"], stored["documents"]):
    if doc_id in [
        "1FurWDiK9A4_0",
        "1FurWDiK9A4_1",
        "1FurWDiK9A4_2",
        "1FurWDiK9A4_3"
    ]:

        print("\n" + "=" * 80)
        print("DOCUMENT ID:", doc_id)
        print("=" * 80)
        print(content)