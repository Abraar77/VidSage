
from datetime import datetime, timezone
import logging

from app.database import SessionLocal
from app.models import AnswerEvaluation, EvaluationSettings

from LLM_EVALS.llm_judge.faithfulness_evaluator import (
    evalutate_faithfulness
)

from LLM_EVALS.llm_judge.answer_relevance_evaluator import (
    relevence
)


logger = logging.getLogger(__name__)


def get_evaluation_settings(db):
    """
    Fetch fresh evaluation settings from PostgreSQL.
    """
    db.expire_all()

    return db.query(EvaluationSettings).filter(
        EvaluationSettings.id == 1
    ).first()


def evaluation_is_enabled(db, setting_name):
    """
    Check both the global switch and an individual evaluator switch.
    """
    settings = get_evaluation_settings(db)

    if settings is None:
        return False

    return (
        settings.online_evaluation_enabled
        and getattr(settings, setting_name)
    )


def mark_completed_if_finished(db, evaluation):
    """
    Set completed_at when both evaluators reach a terminal status.
    """
    terminal_statuses = {
        "completed",
        "failed",
        "skipped"
    }

    if (
        evaluation.faithfulness_status in terminal_statuses
        and evaluation.relevance_status in terminal_statuses
    ):
        evaluation.completed_at = datetime.now(timezone.utc)

    db.commit()


def run_one_evaluator(
    db,
    evaluation_id,
    evaluator_function,
    setting_name,
    status_field,
    score_field,
    details_field
):
    """
    Run one evaluator and save its result.
    """

    evaluation = db.query(AnswerEvaluation).filter(
        AnswerEvaluation.id == evaluation_id
    ).first()

    if evaluation is None:
        return

    # Don't rerun an evaluator that has already been processed.
    if getattr(evaluation, status_field) != "pending":
        return

    # Check the switches immediately before starting.
    if not evaluation_is_enabled(db, setting_name):

        setattr(evaluation, status_field, "skipped")

        db.commit()

        mark_completed_if_finished(db, evaluation)

        return

    # Mark the evaluator as running.
    setattr(evaluation, status_field, "running")

    db.commit()

    try:

        # Run the existing LLM judge.
        result = evaluator_function(
            evaluation.evaluation_snapshot
        )

        # Support either a dictionary or a Pydantic result.
        if hasattr(result, "model_dump"):
            result = result.model_dump()

        if not isinstance(result, dict):
            raise TypeError("Evaluator must return a dictionary or Pydantic model")

        score = float(result["score"])

        if not 0 <= score <= 1:
            raise ValueError("Evaluator score must be between 0 and 1")

        # Reload the database record.
        evaluation = db.query(AnswerEvaluation).filter(
            AnswerEvaluation.id == evaluation_id
        ).first()

        # Save the individual score and full evaluator output.
        setattr(evaluation, score_field, score)

        setattr(evaluation, details_field, result)

        setattr(evaluation, status_field, "completed")

        db.commit()

        logger.info(
            "%s completed for evaluation %s: %s",
            setting_name,
            evaluation_id,
            score
        )

    except Exception as error:

        db.rollback()

        logger.exception(
            "%s failed for evaluation %s",
            setting_name,
            evaluation_id
        )

        evaluation = db.query(AnswerEvaluation).filter(
            AnswerEvaluation.id == evaluation_id
        ).first()

        if evaluation is not None:

            setattr(evaluation, status_field, "failed")

            setattr(
                evaluation,
                details_field,
                {"error": str(error)}
            )

            db.commit()

    finally:

        evaluation = db.query(AnswerEvaluation).filter(
            AnswerEvaluation.id == evaluation_id
        ).first()

        if evaluation is not None:
            mark_completed_if_finished(db, evaluation)


def run_online_evaluation(evaluation_id: int):
    """
    Entry point called by FastAPI BackgroundTasks.
    """

    # Create a separate database session for background work.
    db = SessionLocal()

    try:

        evaluation = db.query(AnswerEvaluation).filter(
            AnswerEvaluation.id == evaluation_id
        ).first()

        if evaluation is None:
            logger.error(
                "Evaluation record %s not found",
                evaluation_id
            )
            return

        # Run Faithfulness if it is pending and enabled.
        run_one_evaluator(
            db=db,
            evaluation_id=evaluation_id,
            evaluator_function=evalutate_faithfulness,
            setting_name="faithfulness_enabled",
            status_field="faithfulness_status",
            score_field="faithfulness_score",
            details_field="faithfulness_details"
        )

        # Run Answer Relevance if it is pending and enabled.
        run_one_evaluator(
            db=db,
            evaluation_id=evaluation_id,
            evaluator_function=relevence,
            setting_name="answer_relevance_enabled",
            status_field="relevance_status",
            score_field="answer_relevance_score",
            details_field="relevance_details"
        )

    except Exception:

        db.rollback()

        logger.exception(
            "Online evaluation task failed for record %s",
            evaluation_id
        )

    finally:

        # Always close the background task's own session.
        db.close()
