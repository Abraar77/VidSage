from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import EvaluationSettings,AnswerEvaluation
from sqlalchemy import func
from app.schemas.evaluation import EvaluationSettingsUpdate

router = APIRouter(
    prefix="/api/evaluation",
    tags=["Evaluation"]
)

# GET CURRENT EVALUATION SETTINGS
@router.get("/settings")
def get_evaluation_settings(
    db: Session = Depends(get_db)
):

    settings = db.query(EvaluationSettings).filter(
        EvaluationSettings.id == 1
    ).first()

    if settings is None:
        raise HTTPException(
            status_code=500,
            detail="Evaluation settings were not initialized"
        )

    return {
        "online_evaluation_enabled": settings.online_evaluation_enabled,
        "faithfulness_enabled": settings.faithfulness_enabled,
        "answer_relevance_enabled": settings.answer_relevance_enabled,
        "updated_at": settings.updated_at
    }

# UPDATE EVALUATION SETTINGS
@router.patch("/settings")
def update_evaluation_settings(
    request: EvaluationSettingsUpdate,
    db: Session = Depends(get_db)
):

    settings = db.query(EvaluationSettings).filter(
        EvaluationSettings.id == 1
    ).first()

    if settings is None:
        raise HTTPException(
            status_code=500,
            detail="Evaluation settings were not initialized"
        )

    # Get only the fields sent by the frontend
    updates = request.model_dump(exclude_unset=True)

    if not updates:
        raise HTTPException(
            status_code=400,
            detail="No settings provided"
        )

    try:

        # Reject explicit null values
        if any(value is None for value in updates.values()):
            raise HTTPException(
                status_code=422,
                detail="Setting values must be true or false"
            )

        # Update only the supplied fields
        for field, value in updates.items():
            setattr(settings, field, value)

        db.commit()
        db.refresh(settings)

        return {
            "message": "Evaluation settings updated successfully",
            "online_evaluation_enabled": settings.online_evaluation_enabled,
            "faithfulness_enabled": settings.faithfulness_enabled,
            "answer_relevance_enabled": settings.answer_relevance_enabled,
            "updated_at": settings.updated_at
        }

    except HTTPException:
        raise

    except Exception:
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Could not update evaluation settings"
        )


@router.get("/analyst")
def calculate_average(db:Session=Depends(get_db)):

    try:
        result=db.query(
            func.avg(AnswerEvaluation.faithfulness_score),
            func.avg(AnswerEvaluation.answer_relevance_score),
            func.count(AnswerEvaluation.faithfulness_score),
            func.count(AnswerEvaluation.answer_relevance_score)
            
        ).first()

        average_faithfulness=result[0]
        average_relevance=result[1]
        faithfulness_count=result[2]
        relevance_count=result[3]
        
        return{
            "average_faithfulness":(
                round(float(average_faithfulness),4)
                if average_faithfulness is not None
                else None
            ),
            "average_relevance":(
                round(float(average_relevance),4)
                if average_relevance is not None
                else None
            ),
            "faithfulness_evaluated":faithfulness_count,
            "relevance_evaluated":relevance_count
        }

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="could not fetch evaluation analystics"
        )
    