import tiktoken

_encoder = tiktoken.get_encoding("cl100k_base")


def count_tokens(text: str) -> int:
    """Count the number of tokens in a string using cl100k_base encoding."""
    return len(_encoder.encode(text))


def truncate_to_token_limit(text: str, max_tokens: int) -> str:
    """Truncate text so it fits within the given token limit."""
    tokens = _encoder.encode(text)
    if len(tokens) <= max_tokens:
        return text
    return _encoder.decode(tokens[:max_tokens])


def count_messages_tokens(messages: list[dict]) -> int:
    """
    Estimate total token count for a list of chat messages.
    Adds 4 tokens overhead per message (role + structural tokens).
    """
    total = 0
    for msg in messages:
        total += count_tokens(msg.get("content", ""))
        total += 4  # overhead per message
    return total
