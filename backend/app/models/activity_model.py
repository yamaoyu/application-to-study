from typing import Literal

from pydantic import BaseModel, field_validator

from app.domain.activity.activity import ActivityStatus
from app.models.common_model import BulkResultStatus, CheckDate
from app.models.types.money_serializer import Money


class RegisterActivities(BaseModel):
    date: str
    target_time: float
    actual_time: float
    status: ActivityStatus
    message: str


class TargetTimeIn(BaseModel):
    target_time: float
    date: str

    @field_validator("date")
    def validate_date(cls, v):
        year, month, day = map(int, v.split("-"))
        CheckDate(year=year, month=month, day=day)
        return v


class MultiTargetTimeIn(BaseModel):
    activities: list[TargetTimeIn]

    @field_validator("activities")
    def validate_activities(cls, activities):
        if not activities:
            raise ValueError("登録する活動時間の指定がありません")

        return activities


class RegisterTargetTimeSuccess(BaseModel):
    date: str
    target_time: float
    result: Literal[BulkResultStatus.SUCCESS]
    reason: None


class RegisterTargetTimeFailure(BaseModel):
    date: str
    target_time: None
    result: Literal[BulkResultStatus.ERROR]
    reason: str


class RegisterTargetTimeResponse(BaseModel):
    success_count: int
    error_count: int
    results: list[RegisterTargetTimeSuccess | RegisterTargetTimeFailure]


class ActualTimeIn(BaseModel):
    actual_time: float
    date: str

    @field_validator("date")
    def validate_date(cls, v):
        year, month, day = map(int, v.split("-"))
        CheckDate(year=year, month=month, day=day)
        return v


class MultiActualTimeIn(BaseModel):
    activities: list[ActualTimeIn]

    @field_validator("activities")
    def validate_activities(cls, activities):
        if not activities:
            raise ValueError("登録する目標時間の指定がありません")

        return activities


class RegisterActualTimeSuccess(BaseModel):
    date: str
    actual_time: float
    result: Literal[BulkResultStatus.SUCCESS]
    reason: None


class RegisterActualTimeFailure(BaseModel):
    date: str
    actual_time: None
    result: Literal[BulkResultStatus.ERROR]
    reason: str


class RegisterActualTimeResponse(BaseModel):
    success_count: int
    error_count: int
    results: list[RegisterActualTimeSuccess | RegisterActualTimeFailure]


class FinishActivityRequest(BaseModel):
    dates: list[str]

    @field_validator("dates")
    def validate_dates(cls, dates):
        if not dates:
            raise ValueError("終了する日付が指定されていません")

        for date_str in dates:
            year, month, day = map(int, date_str.split("-"))
            CheckDate(year=year, month=month, day=day)
        return dates


class FinishActivitySuccess(BaseModel):
    date: str
    status: ActivityStatus
    bonus: Money
    penalty: Money
    result: Literal[BulkResultStatus.SUCCESS]
    reason: None


class FinishActivityFailure(BaseModel):
    date: str
    status: None = None
    bonus: None = None
    penalty: None = None
    result: Literal[BulkResultStatus.ERROR]
    reason: str


class FinishActivityResponse(BaseModel):
    success_count: int
    error_count: int
    pay_adjustment: Money
    total_bonus: Money
    total_penalty: Money
    results: list[FinishActivitySuccess | FinishActivityFailure]


class ValidateStatus(BaseModel):
    status: ActivityStatus


class getDayActivityResponse(BaseModel):
    activity_id: int
    date: str
    target_time: float
    actual_time: float
    status: ActivityStatus
    bonus: Money
    penalty: Money


class OneActivity(BaseModel):
    date: str
    target_time: float
    actual_time: float
    status: ActivityStatus
    bonus: Money
    penalty: Money


class ActivitySummary(BaseModel):
    total_income: Money
    salary: Money
    pay_adjustment: Money
    bonus: Money
    penalty: Money
    success_days: int
    fail_days: int


class getMonthActivityResponse(ActivitySummary):
    activity_list: list[OneActivity] | list


class MonthlyInfo(BaseModel):
    salary: Money | None = None
    pay_adjustment: Money | None = None
    bonus: Money | None = None
    penalty: Money | None = None
    success_days: int | None = None
    fail_days: int | None = None


class getYearActivityResponse(ActivitySummary):
    monthly_info: dict[str, MonthlyInfo | None]


class getAllActivitiesResponse(ActivitySummary):
    pass


class getActivitiesByStatusResponse(BaseModel):
    activities: list[getDayActivityResponse]
