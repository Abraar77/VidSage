
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.output_parsers import StrOutputParser
from langchain_core.messages import HumanMessage, AIMessage
import time
from langchain_core.runnables import RunnableParallel, RunnableLambda
from LLM_EVALS.llm_judge.evaluation_snapshot import create_evaluation_snapshot
# from LLM_EVALS.llm_judge.faithfulness_evaluator import evalutate_faithfulness
# from LLM_EVALS.llm_judge.answer_relevance_evaluator import relevence

import json

from app.services.vector_store import (
    vector_store,
    retrieve_conversation_memories
)



# Initialize Gemini LLM
llm = ChatGoogleGenerativeAI(
    model="gemini-3.5-flash-lite",
    temperature=0
)

contextualization_prompt = ChatPromptTemplate.from_messages([
    (
        "system",
        """
        You are a query contextualization assistant.

        Your job is to rewrite the user's latest question
        into a standalone question that can be understood
        without seeing the previous conversation.

        Use the conversation history to resolve:
        - Pronouns such as it, they, he, she, this and that.
        - References to earlier explanations.
        - References to previously mentioned concepts.
        - Incomplete or ambiguous follow-up questions.
        -use the summary to understand the entire picture
        of the conversation-->{summary}

        Rules:
        1. Preserve the original meaning and intent.
        2. Do not answer the question.
        3. Do not introduce information that isn't supported
           by the conversation.
        4. If the question is already standalone, return it
           unchanged.
        5. Return ONLY the rewritten question.
        """
    ),
    MessagesPlaceholder(variable_name="chat_history"),
    ("human", "{question}")
])

contextualization_chain = (
    contextualization_prompt
    | llm
    | StrOutputParser()
)

def rewrite_question(question: str, chat_history: list = None, summary:str="") -> str:

    # Convert database messages into LangChain messages
    formatted_history = []

    for message in chat_history or []:

        if message["role"] == "user":
            formatted_history.append(
                HumanMessage(content=message["content"])
            )

        elif message["role"] == "assistant":
            formatted_history.append(
                AIMessage(content=message["content"])
            )

    # Generate a standalone question
    standalone_question = contextualization_chain.invoke({
        "chat_history": formatted_history,
        "question": question,
        "summary": summary
    })

    return standalone_question.strip()

# Create prompt template


prompt = ChatPromptTemplate.from_messages([
    (
        "system",
        """
        You are a helpful YouTube video assistant.
        
        LANGUAGE INSTRUCTIONS:

        1. Always generate your final response in English.
        2. The retrieved transcript may be in Hindi, Urdu, or any other language.
        3. Understand the retrieved context in its original language.
        4. Translate and interpret relevant information internally when necessary.
        5. Never generate the final answer in the transcript's language.
        6. The language of the retrieved documents must not determine
        the language of your response.
        7. Only respond in another language if the user explicitly
        requests that language.

        You will receive four types of context:

        1. Transcript Context:
           Relevant information retrieved from the YouTube video.

        2. Older Conversation Memories:
           Relevant exchanges retrieved from ChromaDB.

        3. Recent Conversation History:
           The latest messages in the current conversation.

        4. Rolling Conversation Summary:
           A compressed summary of older conversation exchanges.

        Instructions:

        - Use transcript context as the primary source
          for factual information about the video.
        - Use older memories and the rolling summary
          to understand previous discussions.
        - Use recent history to understand the current
          discussion and references.
        - Do not invent facts.
        - Do not claim something was mentioned in the
          transcript if it wasn't.
        - If video information is unavailable in the
          transcript, say so.
        - Keep answers clear and informative.

        Transcript Context:
        {context}

        Older Conversation Memories:
        {memory_context}

        Rolling Conversation Summary:
        {summary}
        """
    ),
    MessagesPlaceholder(variable_name="chat_history"),
    ("human", "{question}")
])



summary_prompt = ChatPromptTemplate.from_messages([
    (
        "system",
        """
        You are a conversation memory summarization assistant.

        Your job is to maintain a concise, accurate,
        continuously updated summary of a conversation.

        You will receive:
        1. The previous conversation summary.
        2. New completed conversation turns.

        Instructions:
        - Preserve important facts and explanations.
        - Preserve user preferences and corrections.
        - Preserve decisions and conclusions.
        - Preserve unresolved questions.
        - Retain important technical terms and names.
        - Remove repetition and irrelevant details.
        - Never invent information.
        - Do not answer the user's questions.
        - Produce a self-contained updated summary.

        Previous summary:
        {previous_summary}
        """
    ),
    ("human", "New conversation turns:\n{new_turns}")
])


# Create the RAG chain
rag_chain = prompt | llm | StrOutputParser()

summary_chain = summary_prompt | llm | StrOutputParser()


def retrieve_transcript(inputs):
    return vector_store.similarity_search(
        query=inputs["standalone_question"],
        k=4,
        filter={"video_id": inputs["video_id"]}
    )


def retrieve_memories(inputs):
    return retrieve_conversation_memories(
        query=inputs["standalone_question"],
        conversation_id=inputs["conversation_id"],
        exclude_document_ids=inputs["exclude_document_ids"],
        k=5
    )


# Execute both retrieval operations concurrently
retrieval_chain = RunnableParallel(
    transcript=RunnableLambda(retrieve_transcript),
    memories=RunnableLambda(retrieve_memories)
)

def generate_conversation_summary(
    previous_summary: str,
    new_turns: str
) -> str:

    updated_summary = summary_chain.invoke({
        "previous_summary": previous_summary or "No previous summary.",
        "new_turns": new_turns
    })

    return updated_summary.strip()


def log_token_count(label: str, text: str):
    token_count = llm.get_num_tokens(text or "")
    print(f"{label}: {token_count} tokens")



def answer_question(
    video_id: str,
    conversation_id: int,
    question: str,
    chat_history: list = None,
    conversation_summary: str = ""
):

    total_start = time.perf_counter()
    
    start = time.perf_counter()
    # 1. Rewrite the question using recent conversation history
    standalone_question = rewrite_question(
        question,
        chat_history,
        conversation_summary
    )

    print(
        f"Contextualization time: "
        f"{time.perf_counter() - start:.2f}s"
    )

    print(f"Original question: {question}")
    print(f"Standalone question: {standalone_question}")

    print("\n\n")

    print("Rolling summary received:", bool(conversation_summary))
    
    


        # Extract assistant message IDs from recent history.
    recent_document_ids = [
        f"conversation_{conversation_id}_turn_{message['id']}"
        for message in chat_history or []
        if message["role"] == "assistant"
    ]

    # Retrieve transcript chunks and conversation memories in parallel
    retrieval_start = time.perf_counter()

    retrieval_results = retrieval_chain.invoke({
        "standalone_question": standalone_question,
        "video_id": video_id,
        "conversation_id": conversation_id,
        "exclude_document_ids": recent_document_ids
    })

    docs = retrieval_results["transcript"]
    memory_docs = retrieval_results["memories"]

    print(
        f"Parallel retrieval time: "
        f"{time.perf_counter() - retrieval_start:.2f}s"
    )

    print("Excluded document IDs:", recent_document_ids)

    print(
        "Retrieved document IDs:",
        [
            f"conversation_{conversation_id}_turn_{doc.metadata['assistant_message_id']}"
            for doc in memory_docs
        ]
    )
    # 4. Combine transcript chunks
    context = "\n\n".join(
        doc.page_content for doc in docs
    )

    if not context:
        context = "No relevant transcript information was retrieved."

    # 5. Combine older conversation memories
    memory_context = "\n\n".join(
        doc.page_content for doc in memory_docs
    )

    if not memory_context:
        memory_context = "No relevant older conversation memories found."

    print(f"Transcript chunks retrieved: {len(docs)}")
    print(f"Conversation memories retrieved: {len(memory_docs)}")

    # 6. Convert recent history into LangChain messages
    formatted_history = []

    for message in chat_history or []:

        if message["role"] == "user":
            formatted_history.append(
                HumanMessage(content=message["content"])
            )

        elif message["role"] == "assistant":
            formatted_history.append(
                AIMessage(content=message["content"])
            )
    
    # Token count for each context component
    log_token_count("Transcript context", context)
    log_token_count("Conversation memories", memory_context)
    log_token_count("Rolling summary", conversation_summary)
    log_token_count(
        "Recent chat history",
        "\n".join(
            f"{message['role']}: {message['content']}"
            for message in (chat_history or [])
        )
    )
    log_token_count("Current question", question)
    log_token_count("Standalone question", standalone_question)   
    
    
    # 7. Format the complete RAG prompt
    formatted_prompt = prompt.format_prompt(
        context=context,
        memory_context=memory_context,
        summary=conversation_summary or "No previous summary available.",
        chat_history=formatted_history,
        question=question
    )

    # Convert the complete prompt into text
    prompt_text = formatted_prompt.to_string()

    formated_contextual_prompt=contextualization_prompt.format_prompt(
        chat_history=formatted_history,
        question=question,
        summary=conversation_summary or "No previous summary available."
    )

    contextual_prompt_text= formated_contextual_prompt.to_string()
    log_token_count("contextual prompt text", contextual_prompt_text)

    # Count total prompt tokens
    log_token_count("Complete formatted RAG prompt", prompt_text)    
    
    start=time.perf_counter()

    # 7. Generate the final answer
    answer = rag_chain.invoke({
        "context": context,
        "memory_context": memory_context,
        "summary": conversation_summary or "No previous summary available.",
        "chat_history": formatted_history,
        "question": question
    })

    print(
    f"Final generation time: "
    f"{time.perf_counter() - start:.2f}s"
)

    print(
        f"Total RAG time: "
        f"{time.perf_counter() - total_start:.2f}s"
    )


    # Capture exactly what the answer-generation model received.
    evaluation_sample = create_evaluation_snapshot(

        original_question=question,

        retrieval_query=standalone_question,

        transcript_docs=docs,

        memory_docs=memory_docs,

        transcript_context=context,

        memory_context=memory_context,

        summary=conversation_summary or "No previous summary available.",

        recent_chat_history=formatted_history,

        generated_answer=answer,

        conversation_id=conversation_id
    )

    print(json.dumps(evaluation_sample, indent=4, ensure_ascii=False))

    # test_snapshot = evaluation_sample.copy()
    #test to check if our llm judge can point unsupported claims injecting hallucination
    # test_snapshot["generated_answer"] += (
    #     "\nThe operating system also supports Wi-Fi, "
    #     "multitasking, facial recognition and cloud gaming."
    # )
    
    
    #test to check if our llm judge can comtradictive claims
#     test_snapshot["generated_answer"] += (
#     "\nThe operating system took only 3 days to build."
# )
  
  #replacing the entire answer with our own 
    # test_snapshot["generated_answer"] = (
    #     "The operating system took only 3 days to build."
    # )

    # test_result = evalutate_faithfulness(test_snapshot)

    # print(json.dumps(
    #     test_result,
    #     indent=4,
    #     ensure_ascii=False
    # ))

    # faithfulness_result= evalutate_faithfulness(evaluation_sample)

    # print(
    # json.dumps(
    #     faithfulness_result,
    #     indent=4,
    #     ensure_ascii=False
    # ))

    
    #test the irrelevent results
    # test_snapshot = evaluation_sample.copy()

    # test_snapshot["original_question"] = (
    #     "Which three products did Fable design with Diode?"
    # )

    # test_snapshot["generated_answer"] = (
    #     "The operating system took 8 days to build "
    #     "and boots on a real laptop with its own kernel and drivers."
    # ) #---> result-->answer relevenvce is 0.0 meaning it did not address the user query completely irrelevent
    
    
    #test for False but relevant answer
    # test_snapshot["original_question"] = (
    #     "Which three products did Fable design with Diode?"
    # )

    # test_snapshot["generated_answer"] = (
    #     "Fable designed a voice assistant hub, "
    #     "a USB speaker phone and a handheld virtual pet, "
    #     "all equipped with wireless charging."
    # )

    # print(relevence(test_snapshot)) 
    
    #print the actuall relevence

    # relevence_result=relevence(evaluation_sample)
    

    # print(
    # json.dumps(
    #     relevence_result,
    #     indent=4,
    #     ensure_ascii=False
    # ))

    


# Return the answer and its evaluation snapshot.

    return {
        "answer": answer,
        "evaluation_snapshot": evaluation_sample
    }

