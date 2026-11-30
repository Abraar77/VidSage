from app.services.vector_store import vector_store
import math

VIDEO_ID = "1FurWDiK9A4"
MAX_K = 8
MIN_RELEVANCE = 0.55


EVALUATION_CASES = [
    {
        "case_id": "001",
        "question": (
            "According to the narrator, how are Fable and "
            "Mythos related, and what is the difference?"
        ),
        "gold_ids": ["1FurWDiK9A4_1"],
        "task_type":"comparision",
    },
    {
        "case_id": "002",
        "question": (
            "What input and output prices does the narrator "
            "state for Fable and Mythos?"
        ),
        "gold_ids": ["1FurWDiK9A4_1"],

        "task_type":"factual"
    },
    {
        "case_id": "003",
        "question": (
            "What did Fable build from an empty folder, "
            "what was the final score for fable on thoroughbench "
            "and what capabilities did the resulting OS have?"
            "how good was the 3d horse that narrator built with claude?"
        ),
        "gold_ids": [
            
            "1FurWDiK9A4_2",
            "1FurWDiK9A4_3",
            "1FurWDiK9A4_4",
            "1FurWDiK9A4_5"
        ],

        "task_type":"multi_question"
    },
    {
        "case_id": "004",
        "question": (
            "Which three products did Fable design with "
            "the circuit board company Diode?"
        ),
        "gold_ids": ["1FurWDiK9A4_2"],

        "task_type":"factual"
    },
    
    {
        "case_id":"005",
        "question": (
            "summarize the entire video"
        ),

       "gold_ids": [
            "1FurWDiK9A4_0",
            "1FurWDiK9A4_1",
            "1FurWDiK9A4_2",
            "1FurWDiK9A4_3",
            "1FurWDiK9A4_4",
            "1FurWDiK9A4_5",
            "1FurWDiK9A4_6",
            "1FurWDiK9A4_7"
        ],

        "task_type":"factual"
    }
]



# 1. Precision@K

def precision_at_k(retrieved_ids, gold_ids, k):

    top_k = retrieved_ids[:k]

    if not top_k:
        return 0.0

    relevant = sum(
        1 for doc_id in top_k
        if doc_id in gold_ids
    )

    return relevant / len(top_k)


# 2. Recall@K

def recall_at_k(retrieved_ids, gold_ids, k):

    if not gold_ids:
        return None

    top_k = retrieved_ids[:k]

    relevant_found = len(
        set(top_k).intersection(gold_ids)
    )

    return relevant_found / len(gold_ids)


# 3. Hit Rate@K

def hit_rate_at_k(retrieved_ids, gold_ids, k):

    top_k = retrieved_ids[:k]

    return int(
        any(doc_id in gold_ids for doc_id in top_k)
    )


# 4. Reciprocal Rank

def reciprocal_rank(retrieved_ids, gold_ids, k):

    for rank, doc_id in enumerate(
        retrieved_ids[:k],
        start=1
    ):

        if doc_id in gold_ids:
            return 1 / rank

    return 0.0


# 5. DCG@K

def dcg_at_k(relevance_scores, k):

    score = 0.0

    for rank, relevance in enumerate(
        relevance_scores[:k],
        start=1
    ):

        gain = (2 ** relevance) - 1
        discount = math.log2(rank + 1)

        score += gain / discount

    return score


# 6. NDCG@K

def ndcg_at_k(retrieved_ids, gold_ids, k):

    if not gold_ids:
        return None

    # Binary relevance: 1 = relevant, 0 = irrelevant
    relevance_scores = [
        1 if doc_id in gold_ids else 0
        for doc_id in retrieved_ids[:k]
    ]

    actual_dcg = dcg_at_k(relevance_scores, k)

    # Construct the ideal ranking.
    ideal_scores = [
        1
    ] * min(len(gold_ids), k)

    ideal_dcg = dcg_at_k(ideal_scores, k)

    if ideal_dcg == 0:
        return 0.0

    return actual_dcg / ideal_dcg


# 7. Run evaluation

def run_retrieval_evaluation():

    all_results = []

    print("\nSTARTING RETRIEVAL EVALUATION")
    print(f"Video ID: {VIDEO_ID}")
    # print(f"K: {K}")

    for case in EVALUATION_CASES:

        gold_ids = set(case["gold_ids"])

        print("\n" + "=" * 60)
        print(f"CASE: {case['case_id']}")
        print(f"ORIGNAL QUESTION: {case['question']}")
        print(f"Task Type: {case['task_type']}")


    

        # Retrieve documents using VidSage's existing retriever.
        results = vector_store.similarity_search_with_relevance_scores(
            query=case["question"],
            k=MAX_K,
            filter={"video_id": VIDEO_ID}
        )

        filtered_result = [
        (doc, score)
        for doc, score in results
        if score >= MIN_RELEVANCE
    ]

        print("\n Retrieval Score")

        for rank,(doc,score) in enumerate(filtered_result, start=1):
            
            print(f"\nRank: {rank}")
            print(f"Document: {doc.id}")
            print(f"Relevance score: {score:.4f}")

        # retriever= vector_store.as_retriever(
        #     search_type="mmr",
        #     search_kwargs={
        #         "k":K,
        #         "fetch_k":20,
        #         "lambda_mult":0.8,
        #         "filter":{"video_id": VIDEO_ID}
        #     }
        # )

        # docs=retriever.invoke(case["question"])

        # Extract documents separately
        retrieved_docs = [
            doc for doc, score in filtered_result
]

        retrieved_ids = [
            doc.id for doc in retrieved_docs
        ]

        print("\nADAPTIVE RETRIEVAL RESULTS:")
        print(f"Maximum K: {MAX_K}")
        print(f"Threshold: {MIN_RELEVANCE}")
        print(f"Chunks retrieved: {len(retrieved_docs)}")

        


        print("\nRETRIEVED DOCUMENTS:")

        for rank, doc in enumerate(retrieved_docs, start=1):

            is_relevant = doc.id in gold_ids

            print(f"\nRank: {rank}")
            print(f"Document ID: {doc.id}")
            print(f"Relevant: {is_relevant}")
            print(f"Content: {doc.page_content}")

        # Calculate metrics for this query.
        precision = precision_at_k(
            retrieved_ids, gold_ids, len(retrieved_docs)
        )

        recall = recall_at_k(
            retrieved_ids, gold_ids, len(retrieved_docs)
        )

        hit_rate = hit_rate_at_k(
            retrieved_ids, gold_ids, len(retrieved_docs)
        )

        rr = reciprocal_rank(
            retrieved_ids, gold_ids, len(retrieved_docs)
        )

        ndcg = ndcg_at_k(
            retrieved_ids, gold_ids, len(retrieved_docs)
        )

        print("\nMETRICS:")
        print(f"Precision@{len(retrieved_docs)}: {precision:.2%}")
        print(f"Recall@{len(retrieved_docs)}: {recall:.2%}")
        print(f"Hit Rate@{len(retrieved_docs)}: {hit_rate}")
        print(f"Reciprocal Rank: {rr:.4f}")
        print(f"NDCG@{len(retrieved_docs)}: {ndcg:.4f}")

        all_results.append({
            "case_id": case["case_id"],
            "task_type":case["task_type"],
            "precision": precision,
            "recall": recall,
            "hit_rate": hit_rate,
            "rr": rr,
            "ndcg": ndcg
        })

    # Calculate average metrics across all cases.
    print("\n" + "=" * 60)
    print("OVERALL EVALUATION RESULTS")

    for metric in [
        
        "precision",
        "recall",
        "hit_rate",
        "rr",
        "ndcg"
    ]:

        scores = [
            result[metric]
            for result in all_results
            if result[metric] is not None
        ]

        average = sum(scores) / len(scores)

        print(f"Average {metric}: {average:.4f}")
        # print(f"score:{scores}")
        # print(f"all result:{all_results}")

    print("\nEVALUATION COMPLETED!")


if __name__ == "__main__":
    run_retrieval_evaluation()