from answer_correctness_evaluator import (
    evaluation_correctness
)

result = evaluation_correctness(

    question=(
        "Which three products did Fable design with Diode?"
    ),

    reference_answer=(
        """Fable designed a voice assistant hub, 
        a USB speaker phone and a handheld virtual pet."""
    ),

    refrence_facts=[
        "Voice assistant hub",
        "USB speaker phone",
        "Handheld virtual pet"
    ],
    #test A
    # generated_answer=(
    #     "Fable designed a voice assistant hub, "
    #     "a USB speaker phone and a smartwatch."
    # )
    
    #Test B Paraphrased answer
#     generated_answer = (
#     """The three things were a hardware-based voice assistant, 
#     a USB speakerphone and a portable digital pet."""
# )

    #Test C Completely incorrect answer
#     generated_answer = (
#     """Fable designed a smartwatch, a gaming laptop 
#     and a wireless keyboard."""
# )
   #Test D
    generated_answer = (
    """Fable designed a voice assistant hub, 
    a USB speaker phone and Handheld virtual pet. And it also build a game soo good that it resembles with GTA6"""
)
)


import json

print(json.dumps(
    result,
    indent=4,
    ensure_ascii=False
))