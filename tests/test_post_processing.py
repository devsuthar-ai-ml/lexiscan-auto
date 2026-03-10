from src.post_processing import EntityPostProcessor


def test_post_processing_normalizes_entities():
    processor = EntityPostProcessor(termination_min_length=20)

    entities = [
        {"label": "DATE", "text": "Jan 10, 2024"},
        {"label": "AMOUNT", "text": "$ 50,000"},
        {"label": "PARTY_NAME", "text": "between ABC Corp"},
        {
            "label": "TERMINATION_CLAUSE",
            "text": "Either party may terminate this agreement with 30 days notice.",
        },
    ]

    out = processor.process(entities)
    assert out["dates"] == ["2024-01-10"]
    assert out["amounts"] == ["$50,000"]
    assert out["party_names"] == ["ABC Corp"]
    assert len(out["termination_clauses"]) == 1


def test_post_processing_rejects_invalid_amount_without_currency():
    processor = EntityPostProcessor()
    out = processor.process([{"label": "AMOUNT", "text": "50000"}])
    assert out["amounts"] == []

