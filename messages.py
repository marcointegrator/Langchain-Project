from langchain_core.messages import (
    AIMessage,
    HumanMessage,
    message_to_dict,
    messages_from_dict,
)


def messages_to_session(messages: list) -> list[dict]:
    """Converte messaggi LangChain in dict JSON-serializzabili per Flask session."""
    return [message_to_dict(msg) for msg in messages]


def session_to_messages(data: list[dict]) -> list:
    """Ricostruisce messaggi LangChain da dict salvati in session."""
    if not data:
        return []
    return messages_from_dict(data)
