from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel,Field
from typing import Literal,List
from langchain_core.output_parsers import PydanticOutputParser

load_dotenv()

answer_Correctness_judge = ChatGoogleGenerativeAI(
    model="gemini-3.5-flash-lite"
)

class AnswerCorrectness(BaseModel):
    score:float=Field(ge=0,le=1,description="The actual answer correctness score")

    verdict: Literal[
        "highly_correct",
        "mostly_correct",
        "partially_correct",
        "mostly_incorrect",
        "incorrect"
    ]

    matched_facts:List[str]=Field(description="Facts in the generated answer that matches the refrence facts")
    missing_facts:List[str]=Field(description="refrence facts that are missing in the generated answer")
    contradicted_facts:List[str]=Field(description="Facts in the generated answer that contradicts with the refrence facts")
    reason:str=Field(description="Reason for the verdict")

    
parser= PydanticOutputParser(pydantic_object=AnswerCorrectness)


# 4. Create the judge prompt

correctness_prompt = ChatPromptTemplate.from_messages([

    (
        "system",
        """
        You are a strict reference-based answer correctness evaluator.

        Your task is to compare a generated answer against
        a manually verified reference answer and reference facts.

        Follow these rules:

        1. The reference answer and reference facts are
           the ground truth for this evaluation.

        2. Compare the generated answer against the reference.
           Do not use outside knowledge.

        3. Accept paraphrases and different wording when
           the underlying meaning is equivalent.

        4. Check names, numbers, dates, quantities,
           comparisons and important factual details carefully.

        5. Identify reference facts correctly included
           in the generated answer.

        6. Identify required reference facts missing
           from the generated answer.

        7. Identify claims that explicitly contradict
           the reference answer or reference facts.

        8. Do not penalize stylistic differences,
           formatting or harmless additional explanations.

        9. Do not reward a long answer simply because
           it contains more words.

        10. Assign a score between 0.0 and 1.0.

        Scoring rubric:

        0.90 - 1.00: Highly correct.
        All or nearly all important facts are accurate.

        0.75 - 0.89: Mostly correct.
        The main facts are correct, with minor omissions
        or inaccuracies.

        0.50 - 0.74: Partially correct.
        Some important facts are correct, but there
        are meaningful omissions or errors.

        0.25 - 0.49: Mostly incorrect.
        Most important information is inaccurate.

        0.00 - 0.24: Incorrect.
        The answer fundamentally conflicts with the reference
        or fails to provide a correct answer.

        11. The verdict must be consistent with the score.

        12. Explain the score using specific matched,
            missing and contradicted facts.

        {format_instructions}
        """
    ),

    (
        "human",
        """
        ORIGINAL QUESTION:

        {question}

        VERIFIED REFERENCE ANSWER:

        {reference_answer}

        REQUIRED REFERENCE FACTS:

        {reference_facts}

        GENERATED ANSWER:

        {generated_answer}
        """
    )

])

answer_correctness_chain= correctness_prompt|answer_Correctness_judge|parser

def evaluation_correctness(
    question:str,
    reference_answer:str,
    refrence_facts:str,
    generated_answer:str
):

    facts_text="\n".join(
        fact for fact in refrence_facts
    )

    result= answer_correctness_chain.invoke(
        {

        "question": question,

        "reference_answer": reference_answer,

        "reference_facts": facts_text,

        "generated_answer": generated_answer,

        "format_instructions": parser.get_format_instructions()
            
        }
    )

    # 7. Return the evaluation report

    return {

        "metric": "answer_correctness",

        "score": round(result.score, 4),

        "verdict": result.verdict,

        "matched_facts": result.matched_facts,

        "missing_facts": result.missing_facts,

        "contradicted_facts": result.contradicted_facts,

        "reason": result.reason

    }
