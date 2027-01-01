"""Basic chunking for stage A. Splitting by heading comes in B6."""

from langchain_text_splitters import RecursiveCharacterTextSplitter

# Well below the 512 token limit of e5, which also covers the "passage: " prefix.
CHUNK_TOKENS = 200
OVERLAP_TOKENS = 30


def split_text(content: str, tokenizer) -> list[str]:
    splitter = RecursiveCharacterTextSplitter.from_huggingface_tokenizer(
        tokenizer, chunk_size=CHUNK_TOKENS, chunk_overlap=OVERLAP_TOKENS
    )
    return splitter.split_text(content)
