from agent.rag import BM25Retriever, load_chunks


def test_bm25_retrieves_relevant_local_docs():
    retriever = BM25Retriever(load_chunks())
    results = __import__("asyncio").run(retriever.search("international roaming day pass"))
    assert results
    assert results[0].doc == "roaming"


def test_module_readme_is_not_indexed_as_customer_knowledge():
    assert all(chunk.doc.lower() != "readme" for chunk in load_chunks())
