from Src.retriever import PolicyRetriever

mock_clauses = [
    {"id": "§2.4.1", "text": "A household is not eligible where the total countable resources of the household exceed $4,000."},
    {"id": "§6.4.1", "text": "The following are disregarded — (a) the first $120 per month of household earnings from employment"},
    {"id": "§10.5.2", "text": "A sanction is a reduction of the monthly award by 20 per cent for a period"}
]


def test_keyword_retrieval():
    retriever = PolicyRetriever(mock_clauses)
    
    # Query for resources
    results = retriever.retrieve("What is the resource limit?", top_n=1)
    assert len(results) == 1
    assert results[0]["id"] == "§2.4.1"
    
    # Query for earnings disregard
    results = retriever.retrieve("disregard from earnings", top_n=1)
    assert len(results) == 1
    assert results[0]["id"] == "§6.4.1"


def test_section_boost_retrieval():
    retriever = PolicyRetriever(mock_clauses)
    
    # Query explicitly naming a section
    results = retriever.retrieve("Tell me about sanction 10.5.2", top_n=1)
    assert len(results) == 1
    assert results[0]["id"] == "§10.5.2"
