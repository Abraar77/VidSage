from typing import Optional
from pydantic import BaseModel,Field


class EvaluationSettingsUpdate(BaseModel):

    online_evaluation_enabled: Optional[bool]=Field(default=None,examples=["true"])

    faithfulness_enabled: Optional[bool] = Field(default=None,examples=["False"])

    answer_relevance_enabled: Optional[bool] = Field(default=None,examples=["False"])