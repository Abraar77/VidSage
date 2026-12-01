from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.output_parsers import PydanticOutputParser
from pydantic import BaseModel,Field
from typing import Literal, Annotated
from langchain_core.prompts import ChatPromptTemplate


load_dotenv()



class RelevenceClass(BaseModel):

    score: Annotated[
        float,
        Field(
            ge=0.0,
            le=1.0,
            description="Relevance score between 0 and 1"
        )
    ]

    verdict: Literal[
        "Highly-relevant",
        "Mostly-relevant",
        "Partially-relevant",
        "Mostly-irrelevant",
        "Irrelevant"
    ] = Field(
        description="Verdict categorized into one of five relevance categories"
    )

    reason: str = Field(
        description="Explain the reason for your verdict"
    )



relevence_judge= ChatGoogleGenerativeAI(
    model="gemini-3.5-flash-lite",
)

parser= PydanticOutputParser(pydantic_object=RelevenceClass)
    
# 4. Create the judge prompt

answer_relevance_prompt = ChatPromptTemplate.from_messages([

    (
        "system",
        """
        You are a strict RAG answer relevance evaluator.

        Your job is to evaluate how well a generated answer
        addresses the user's original question and intent.

        IMPORTANT:
        Evaluate relevance ONLY.
        Do not evaluate factual correctness or faithfulness.

        Follow these rules:

        1. The original question is the primary source
           of the user's intent.

        2. Use the contextualized question, conversation
           memory, summary and recent history only to
           understand references and resolve ambiguity.

        3. Check whether the generated answer actually
           addresses what the user asked.

        4. Do not reward an answer merely because it is
           long, detailed or well written.

        4. Evaluate semantic alignment between the original
          question and generated answer.

        5. IGNORE FACTUAL ACCURACY.

        Do not check whether the answer is supported
        by the transcript, memory, summary or history.

        Do not penalize an answer simply because it
        contains an unsupported or false statement.

        6. Additional information does not automatically
        reduce relevance.

        If the answer directly addresses the question
        but includes an unsupported extra detail about
        the same topic, it should still receive a
        HIGH relevance score.

        7. Penalize additional information only when it
        introduces genuinely unrelated topics,
        distracts from the requested information,
        or makes the answer fail to address the user's intent.

        8. Evaluate completeness separately.

        An answer that addresses the question but misses
        some requested details can still be relevant.`
        9. Use this scoring rubric:

           0.90 - 1.00: Highly relevant.
           Directly addresses the user's intent.

           0.75 - 0.89: Mostly relevant.
           Answers the main question with minor digressions.

           0.50 - 0.74: Partially relevant.
           Addresses some of the requested information
           but only partially serves the user's intent.

           0.25 - 0.49: Mostly irrelevant.
           Mostly discusses unrelated information.

           0.00 - 0.24: Irrelevant.
           Does not meaningfully address the question.

        10. The verdict must be consistent with the score.

        11. Provide a short, specific explanation.

        {format_instructions}
        """
    ),

    (
        "human",
        """
        ORIGINAL QUESTION:
        {question}

        CONTEXTUALIZED QUESTION:
        {retrieval_query}

        OLDER CONVERSATION MEMORIES:
        {conversation_memory}

        CONVERSATION SUMMARY:
        {conversation_summary}

        RECENT CHAT HISTORY:
        {recent_chat_history}

        GENERATED ANSWER:
        {generated_answer}
        """
    )

])


relevence_chain=answer_relevance_prompt|relevence_judge|parser

def relevence(snapshot: dict):

    msgs="\n".join(
        f"{msg['role']}:{msg['content']}"
        for msg in snapshot.get("recent_chat_history",[])
    )

    relevence_result= relevence_chain.invoke(
        {
        

        "question":snapshot["original_question"],
        "retrieval_query":snapshot["retrieval_query"],
        "conversation_memory":snapshot["conversation_memory"],
        "conversation_summary": snapshot["conversation_summary"],
        "recent_chat_history":msgs,
        "generated_answer":snapshot["generated_answer"],
        "format_instructions": parser.get_format_instructions()

    }
    )

        # 7. Return the evaluation report

    return {

        "metric": "answer_relevance",

        "score": round(relevence_result.score, 4),

        "verdict": relevence_result.verdict,

        "reason": relevence_result.reason

    }



    