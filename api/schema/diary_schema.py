from typing import List
from pydantic import BaseModel


class StreakMonthResponse(BaseModel):
    month: str  # Format: YYYY-MM
    streak_count: int


class MonthlyStreakResponse(BaseModel):
    months: List[StreakMonthResponse]


class StreakResponse(BaseModel):
    month: int
    year: int
    streak_count: int
