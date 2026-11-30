from datetime import datetime, timezone


def serialize_documents(documents):

    serialized = []

    for doc in documents or []:

        serialized.append({
            "document_id": getattr(doc, "id", None),
            "content": doc.page_content,
            "metadata": doc.metadata or {}
        })

    return serialized


def serialize_chat_history(history):

    serialized = []

    for message in history or []:

        if isinstance(message, dict):

            role = message.get("role", "unknown")
            content = message.get("content", "")

        else:

            role = getattr(message, "type", "unknown")
            content = getattr(message, "content", "")

        # Convert LangChain message types into standard roles.
        role_mapping = {
            "human": "user",
            "ai": "assistant",
        }

        role = role_mapping.get(role, role)

        serialized.append({
            "role": role,
            "content": str(content)
        })

    return serialized


def create_evaluation_snapshot(
    original_question,
    retrieval_query,
    transcript_docs,
    memory_docs,
    transcript_context,
    memory_context,
    summary,
    recent_chat_history,
    generated_answer,
    conversation_id=None,
    user_message_id=None,
    assistant_message_id=None
):

    snapshot = {

        "schema_version": "1.0",

        "recorded_at": datetime.now(
            timezone.utc
        ).isoformat(),

        "conversation_id": conversation_id,
        "user_message_id": user_message_id,
        "assistant_message_id": assistant_message_id,

        "original_question": original_question,

        "retrieval_query": retrieval_query,

        "transcript_context": transcript_context or "",

        "conversation_memory": memory_context or "",

        "conversation_summary": summary or "",

        "recent_chat_history": serialize_chat_history(
            recent_chat_history
        ),

        "retrieved_transcript_documents": serialize_documents(
            transcript_docs
        ),

        "retrieved_memory_documents": serialize_documents(
            memory_docs
        ),

        "generated_answer": generated_answer

    }

    return snapshot