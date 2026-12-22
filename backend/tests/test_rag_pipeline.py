"""Tests for chunking, retrieval and evidence checking. Retrieval tests need Ollama running."""

import pytest
from app.runtime.config import KNOWLEDGE_BASE
from app.runtime.qna import quote_is_supported
from app.services.rag_pipeline import rag_pipeline
from app.services.text_chunker import text_chunker


def test_chunks_have_no_template_placeholders():
    chunks = text_chunker.chunk_files(KNOWLEDGE_BASE["files"])
    assert len(chunks) > 50
    for chunk in chunks:
        assert "[" not in chunk['text'], f"placeholder left in {chunk['chunk_id']}"


def test_chunk_ids_unique():
    ids = [chunk['chunk_id'] for chunk in text_chunker.chunk_files(KNOWLEDGE_BASE["files"])]
    assert len(ids) == len(set(ids))


def test_quote_is_supported():
    text = "Employees receive 20 days of Paid Time Off (PTO) per year. You cannot transfer any remaining PTO to the next year."
    assert quote_is_supported("You cannot transfer any remaining PTO to the next year.", text)
    assert quote_is_supported("you cannot transfer remaining PTO to the next year", text)  # dropped word
    assert not quote_is_supported("You can carry forward up to 10 days of PTO.", text)
    assert not quote_is_supported("PTO", text)


def test_quote_with_changed_word_in_the_middle():
    # Real case from the evaluation (Q19): the model wrote "relocate" for "have relocated"
    text = ("If you have relocated or studied at our company's expense, you are bound by your contract "
            "to remain with us for at least two years. If you resign before that period, you may have "
            "to reimburse us for part or all of these expenses.")
    quote = ("If you relocate or studied at our company's expense, you are bound by your contract to "
             "remain with us for at least two years. If you resign before that period, you may have to "
             "reimburse us for part or all of these expenses.")
    assert quote_is_supported(quote, text)


def test_scattered_common_words_are_not_a_quote():
    text = ("You can take your PTO at any time after your first week with us and you can use time off "
            "you haven't accrued yet. You will earn one additional day per year after your first year "
            "with our company, with a cap at 25 days overall. You do not have to specify a reason.")
    assert not quote_is_supported("You can take a sabbatical of 25 days after your first year.", text)


@pytest.fixture(scope="module")
def pipeline():
    try:
        rag_pipeline.load_knowledge_base()
    except Exception as e:
        pytest.skip(f"Ollama unavailable: {e}")
    return rag_pipeline


@pytest.mark.parametrize("question, expected_section", [
    ("Can employees carry forward more than 10 days of leave?", "Paid time off (PTO)"),
    ("Do unused vacation days roll over?", "Paid time off (PTO)"),
    ("How many days of paid sick leave do employees get?", "Sick leave"),
    ("What is the dress code?", "Dress code"),
    ("How much notice should I give before resigning?", "Resignation"),
    ("How many days of bereavement leave are there?", "Bereavement leave"),
    ("What is the annual training budget?", "Employee training and development"),
])
def test_gold_section_in_top3(pipeline, question, expected_section):
    sections = [chunk['section'] for chunk in pipeline.query_documents(question, top_k=3)]
    assert any(expected_section in section for section in sections), sections
