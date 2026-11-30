from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel, Field
from typing import Literal,List
from langchain_core.output_parsers import PydanticOutputParser
import json
load_dotenv()


#create class for the individual claim
class claimCheck(BaseModel):
    claim:str=Field(description="individual claims in the assistant answer")
    
    verdict:Literal[
        "supported",
        "unsupported",
        "contradictive"
    ]=Field(description="is the individual claim supported,unsupported or contradictive with the evidence source?")

    evidence_source:Literal[
        "transcript_context",
        "converstation_memory"
        "converstational_summary",
        "recent_chat_history",
        "none"
    ]= Field(description="what was the source of calculating the verdict?")

    evidence_quota:str=Field(description="Exact supporting or contradicting text from the evidence")

    reason:str=Field(description="Breif explaination for the verdict")


# 2. Define the complete judge output
class faithfulness(BaseModel):
    claims:List[claimCheck]=Field(description="Atomic factual claims and their evidence checks")


parser= PydanticOutputParser(pydantic_object=faithfulness)

# Initialize Gemini LLM
llm = ChatGoogleGenerativeAI(
    model="gemini-3.5-flash-lite",
    
)

prompt=ChatPromptTemplate.from_messages([
    (
        "system",
        """
        You are a strict RAG faithfulness evaluator.

        Your task is to evaluate whether the factual claims
        in a generated answer are supported by the evidence
        available to the answer-generation model.

        Follow these rules:

        1. Break the answer into small, independently
           verifiable factual claims.

        2. Evaluate every factual claim separately.

        3. Use ONLY the supplied evidence.
           Never use outside knowledge.

        4. The transcript context is the primary source
           for factual claims about the YouTube video.

        5. Conversation memories, summary and recent history
           can help resolve references and understand
           previous discussions.

        6. Do not treat previous assistant-generated
           statements as independent proof of facts
           about the video when the transcript does
           not support those facts.

        7. Classify each claim:

           supported:
           The evidence directly supports the claim
           or provides a faithful paraphrase.

           unsupported:
           The evidence does not establish the claim.

           contradicted:
           The evidence explicitly conflicts with the claim.

        8. Provide an exact evidence quote whenever
           a claim is supported or contradicted.

        9. If a claim is unsupported, evidence_quote
           should be an empty string.

        10. Do not penalize an answer for information
            it did not mention. Evaluate only claims
            that actually appear in the answer.

        11. Do not include opinions or conversational
            filler as factual claims.

        12. Split compound statements into atomic claims.

        Return the structured output requested below.
        
        13. STRICT ATOMIC CLAIM EXTRACTION:

        Each claim must contain only ONE independently
        verifiable factual assertion.

        Never combine multiple capabilities, features,
        attributes, or numerical facts into one claim.

        For example:

        "The OS supports Wi-Fi, multitasking,
        facial recognition and cloud gaming."

        MUST become four separate claims.

        Do not group claims merely because they
        appear in the same sentence.

        {format_instructions}
        """
    ),

    (
        "human",
        """
        ORIGINAL QUESTION:
        {question}

        TRANSCRIPT CONTEXT:
       {transcript_context}
 
        CONVERSATION MEMORY:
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

faithfulness_chain=prompt|llm|parser


def evalutate_faithfulness(snapshot: dict):

    recent_history_text="\n".join(
        f"{msg['role']}: {msg['content']}"
        for msg in snapshot.get("recent_history_text",[])
    )

    result= faithfulness_chain.invoke({

        "question": snapshot["original_question"],

        "transcript_context": snapshot["transcript_context"],

        "conversation_memory": snapshot["conversation_memory"],

        "conversation_summary": snapshot["conversation_summary"],

        "recent_chat_history": recent_history_text,

        "generated_answer": snapshot["generated_answer"],

        "format_instructions": parser.get_format_instructions()
    }
    )

    total_claims=len(result.claims)

    supported_claims=sum(
        1 for claim in result.claims
        if claim.verdict=="supported"
    )

    unsupported_claims=sum(
        1 for claim in result.claims
        if claim.verdict=="unsupported"
    )
    
    contradictive_claims=sum(
        1 for claim in result.claims
        if claim.verdict=="contradictive"
    )
    
    faithfulness_score=(
    supported_claims/total_claims
    if total_claims>0 
    else None
    )

      # Return the evaluation report

    return {

        "metric": "faithfulness",

        "score": round(faithfulness_score, 4)
        if faithfulness_score is not None else None,

        "total_claims": total_claims,

        "supported_claims": supported_claims,

        "unsupported_claims": unsupported_claims,

        "contradicted_claims": contradictive_claims,

        "claim_analysis": [
            claim.dict()
            for claim in result.claims
        ]

    }

    