import logging


def get_logger(name: str) -> logging.Logger:
    """
    Return a named logger for use within the Q&A assistant.
    e.g. get_logger("qna"), get_logger("rag_pipeline"), get_logger("text_chunker").
    """
    return logging.getLogger(f"qa_assistant.{name}")
