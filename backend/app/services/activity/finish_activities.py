from datetime import date

from app.domain.activity.activity import Activity, ActivityStatus, Adjustment
from app.domain.activity.exceptions import ActivityAlreadyFinished
from app.domain.income.monthly_income import MonthlySalary
from app.domain.money.constants import ZERO_MONEY
from app.error_codes import ConflictCode, NotFoundCode
from app.models.activity_model import (
    FinishActivityFailure,
    FinishActivityResponse,
    FinishActivitySuccess,
)
from app.models.common_model import BulkResultStatus
from app.repositories.activity_repository import ActivityRepository
from app.repositories.money_repository import MoneyRepository
from app.services.activity.utils import format_date, parse_activity_date


class FinishActivitiesUseCase:
    def __init__(self, db) -> None:
        self.time_repo = ActivityRepository(db)
        self.money_repo = MoneyRepository(db)

    def execute(self, dates: list[str], username: str) -> FinishActivityResponse:
        bonus_sum = ZERO_MONEY
        penalty_sum = ZERO_MONEY
        results = []
        success_count = 0
        error_count = 0

        for date_str in dates:
            parsed_date = parse_activity_date(date_str)
            request_result = self._finish_one_activity(parsed_date, username)
            results.append(request_result)

            if request_result.result == BulkResultStatus.SUCCESS:
                success_count += 1
                bonus_sum += request_result.bonus
                penalty_sum += request_result.penalty
            else:
                error_count += 1

        pay_adjustment = bonus_sum - penalty_sum
        return FinishActivityResponse(
            success_count=success_count,
            error_count=error_count,
            pay_adjustment=pay_adjustment,
            total_bonus=bonus_sum,
            total_penalty=penalty_sum,
            results=results,
        )

    def _finish_one_activity(
        self, parsed_date: date, username: str
    ) -> FinishActivityFailure | FinishActivitySuccess:
        income = self._fetch_monthly_salary(parsed_date, username)
        if not income:
            return self._build_error_result(parsed_date, NotFoundCode.SALARY_NOT_FOUND)
        monthly_income = MonthlySalary(income.salary)

        activity_row = self.time_repo.get_activity_by_date_and_username(
            parsed_date, username
        )
        if not activity_row:
            return self._build_error_result(
                parsed_date, NotFoundCode.ACTIVITY_NOT_FOUND
            )

        try:
            activity = Activity(
                target_time=activity_row.target_time,
                actual_time=activity_row.actual_time,
                status=ActivityStatus(activity_row.status),
                adjustment=Adjustment(ZERO_MONEY, ZERO_MONEY),
            )
            activity.finish(monthly_income)
            with self.time_repo.begin_nested():
                self.time_repo.update_activity_status_and_bonus(
                    activity_row,
                    activity.status.value,
                    activity.adjustment.bonus,
                    activity.adjustment.penalty,
                )
                self.time_repo.flush()
            return self._build_success_result(parsed_date, activity)
        except ActivityAlreadyFinished:
            return self._build_error_result(
                parsed_date, ConflictCode.ACTIVITY_ALREADY_FINISHED
            )

    def _build_error_result(
        self, parsed_date: date, reason: str
    ) -> FinishActivityFailure:
        return FinishActivityFailure(
            date=format_date(parsed_date),
            reason=reason,
            result=BulkResultStatus.ERROR,
            bonus=None,
            penalty=None,
            status=None,
        )

    def _build_success_result(
        self, parsed_date: date, activity: Activity
    ) -> FinishActivitySuccess:
        return FinishActivitySuccess(
            date=format_date(parsed_date),
            status=ActivityStatus(activity.status.value),
            bonus=activity.adjustment.bonus,
            penalty=activity.adjustment.penalty,
            result=BulkResultStatus.SUCCESS,
            reason=None,
        )

    def _fetch_monthly_salary(self, parsed_date: date, username: str):
        income_month = date(parsed_date.year, parsed_date.month, 1)
        return self.money_repo.get_monthly_salary(income_month, username)
