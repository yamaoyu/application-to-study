from datetime import date

from sqlalchemy.exc import IntegrityError

from app.domain.activity.activity import Activity, ActivityStatus, Adjustment
from app.domain.activity.exceptions import ActivityValidationReason, InvalidActivity
from app.domain.money.constants import ZERO_MONEY
from app.error_codes import ConflictCode, NotFoundCode
from app.models.activity_model import (
    RegisterTargetTimeFailure,
    RegisterTargetTimeResponse,
    RegisterTargetTimeSuccess,
)
from app.models.common_model import BulkResultStatus
from app.repositories.activity_repository import ActivityRepository
from app.repositories.money_repository import MoneyRepository
from app.services.activity.error_mapping import to_todo_bad_request_code
from app.services.activity.utils import format_date, parse_activity_date
from lib.log_conf import logger


class RegisterTargetTimeUseCase:
    def __init__(self, db) -> None:
        self.time_repo = ActivityRepository(db)
        self.money_repo = MoneyRepository(db)

    def execute(
        self, activities: list[dict], username: str
    ) -> RegisterTargetTimeResponse:
        results = []
        success_count = 0
        error_count = 0
        for row in activities:
            target_time = row["target_time"]
            parsed_date = parse_activity_date(row["date"])
            request_result = self._register_one_target_time(
                parsed_date, username, target_time
            )
            results.append(request_result)

            if request_result.result == "success":
                success_count += 1
            else:
                error_count += 1

        return RegisterTargetTimeResponse(
            success_count=success_count, error_count=error_count, results=results
        )

    def _register_one_target_time(
        self, parsed_date: date, username: str, target_time: float
    ) -> RegisterTargetTimeSuccess | RegisterTargetTimeFailure:
        try:
            # 目標時間を登録する前に、対象月の月収が存在するか確認
            income_row = self._fetch_monthly_salary(parsed_date, username)
            if not income_row:
                return self._build_error_result(
                    parsed_date, NotFoundCode.SALARY_NOT_FOUND
                )
            activity = Activity(
                target_time,
                0.0,
                ActivityStatus.PENDING,
                Adjustment(ZERO_MONEY, ZERO_MONEY),
            )
            with self.time_repo.begin_nested():
                self.time_repo.create_activity_with_target_time(
                    parsed_date, activity.target_time, username
                )
                self.time_repo.flush()
            logger.info(f"{username}が複数日の目標時間を登録")
            return self._build_success_result(parsed_date, target_time)
        except InvalidActivity:
            return self._build_error_result(
                parsed_date,
                to_todo_bad_request_code(ActivityValidationReason.INVALID_TARGET_TIME),
            )
        except IntegrityError:
            return self._build_error_result(
                parsed_date, ConflictCode.TARGET_TIME_ALREADY_REGISTERED
            )

    def _build_error_result(
        self, parsed_date: date, reason: str
    ) -> RegisterTargetTimeFailure:
        return RegisterTargetTimeFailure(
            date=format_date(parsed_date),
            reason=reason,
            result=BulkResultStatus.ERROR,
            target_time=None,
        )

    def _build_success_result(
        self, parsed_date: date, target_time: float
    ) -> RegisterTargetTimeSuccess:
        return RegisterTargetTimeSuccess(
            date=format_date(parsed_date),
            result=BulkResultStatus.SUCCESS,
            reason=None,
            target_time=target_time,
        )

    def _fetch_monthly_salary(self, parsed_date: date, username: str):
        income_month = date(parsed_date.year, parsed_date.month, 1)
        return self.money_repo.get_monthly_salary(income_month, username)
