from datetime import date

from app.domain.activity.activity import Activity, ActivityStatus, Adjustment
from app.domain.activity.exceptions import ActivityValidationReason, InvalidActivity
from app.domain.money.constants import ZERO_MONEY
from app.error_codes import ConflictCode, NotFoundCode
from app.models.activity_model import (
    RegisterActualTimeFailure,
    RegisterActualTimeResponse,
    RegisterActualTimeSuccess,
)
from app.models.common_model import BulkResultStatus
from app.repositories.activity_repository import ActivityRepository
from app.repositories.money_repository import MoneyRepository
from app.services.activity.error_mapping import to_todo_bad_request_code
from app.services.activity.utils import format_date, parse_activity_date
from lib.log_conf import logger


class RegisterActualTimeUseCase:
    def __init__(self, db) -> None:
        self.time_repo = ActivityRepository(db)
        self.money_repo = MoneyRepository(db)

    def execute(
        self, activities: list[dict], username: str
    ) -> RegisterActualTimeResponse:
        results = []
        success_count = 0
        error_count = 0
        for row in activities:
            actual_time = row["actual_time"]
            parsed_date = parse_activity_date(row["date"])
            request_result = self._update_one_actual_time(
                parsed_date, username, actual_time
            )
            results.append(request_result)

            if request_result.result == "success":
                success_count += 1
            else:
                error_count += 1

        return RegisterActualTimeResponse(
            success_count=success_count, error_count=error_count, results=results
        )

    def _update_one_actual_time(
        self, parsed_date: date, username: str, actual_time: float
    ) -> RegisterActualTimeSuccess | RegisterActualTimeFailure:
        # 活動時間を登録する前に、その日の活動実績が存在するか確認
        income_row = self._fetch_monthly_salary(parsed_date, username)
        if not income_row:
            return self._build_error_result(parsed_date, NotFoundCode.SALARY_NOT_FOUND)

        activity_row = self.time_repo.get_activity_by_date_and_username(
            parsed_date, username
        )
        if not activity_row:
            return self._build_error_result(
                parsed_date, NotFoundCode.ACTIVITY_NOT_FOUND
            )
        try:
            activity = Activity(
                activity_row.target_time,
                actual_time,
                ActivityStatus(activity_row.status),
                Adjustment(ZERO_MONEY, ZERO_MONEY),
            )
            if activity.status.is_finished():
                return self._build_error_result(
                    parsed_date, ConflictCode.ACTIVITY_ALREADY_FINISHED
                )
            with self.time_repo.begin_nested():
                self.time_repo.update_actual_time(activity_row, actual_time)
                self.time_repo.flush()
            logger.info(f"{username}が複数日の実績時間を登録")
            return self._build_success_result(parsed_date, actual_time)
        except InvalidActivity:
            return self._build_error_result(
                parsed_date,
                to_todo_bad_request_code(ActivityValidationReason.INVALID_ACTUAL_TIME),
            )

    def _build_error_result(
        self, parsed_date: date, reason: str
    ) -> RegisterActualTimeFailure:
        return RegisterActualTimeFailure(
            date=format_date(parsed_date),
            reason=reason,
            result=BulkResultStatus.ERROR,
            actual_time=None,
        )

    def _build_success_result(
        self, parsed_date: date, actual_time: float
    ) -> RegisterActualTimeSuccess:
        return RegisterActualTimeSuccess(
            date=format_date(parsed_date),
            result=BulkResultStatus.SUCCESS,
            reason=None,
            actual_time=actual_time,
        )

    def _fetch_monthly_salary(self, parsed_date: date, username: str):
        income_month = date(parsed_date.year, parsed_date.month, 1)
        return self.money_repo.get_monthly_salary(income_month, username)
