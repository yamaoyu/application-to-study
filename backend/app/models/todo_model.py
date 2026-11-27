from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, JsonValue, field_validator
from pydantic_core import PydanticCustomError

from app.models.common_model import BulkResultStatus


class UpsertTodoParams(BaseModel):
    title: str
    due: str
    detail: str | None = None


class TodosCreateRequest(BaseModel):
    todos: list

    @field_validator("todos")
    def validate_todos(cls, todos):
        if not todos:
            raise ValueError("登録するTodoが送られていません")

        return todos


class TodoOperationResponse[T](BaseModel):
    success_count: int
    error_count: int
    results: list[T]


class TodoFinishSuccessResult(BaseModel):
    todo_id: int
    title: str
    result: Literal[BulkResultStatus.SUCCESS]
    reason: None


class TodoFinishFailureResult(BaseModel):
    todo_id: int
    title: str | None
    result: Literal[BulkResultStatus.ERROR]
    reason: str


class TodosFinishResponse(
    TodoOperationResponse[TodoFinishSuccessResult | TodoFinishFailureResult]
):
    pass


class TodoDeleteSuccessResult(TodoFinishSuccessResult):
    pass


class TodoDeleteFailureResult(TodoFinishFailureResult):
    pass


class TodosDeleteResponse(
    TodoOperationResponse[TodoDeleteSuccessResult | TodoDeleteFailureResult]
):
    pass


class TodoUpsertSuccessResult(BaseModel):
    title: str
    due: date
    detail: str | None
    result: Literal[BulkResultStatus.SUCCESS]
    reason: None


class TodoUpsertFailureResult(BaseModel):
    title: JsonValue
    due: JsonValue
    detail: JsonValue
    result: Literal[BulkResultStatus.ERROR]
    reason: str


class TodosCreateResponse(
    TodoOperationResponse[TodoUpsertSuccessResult | TodoUpsertFailureResult]
):
    pass


class TodoEditResponse(TodoOperationResponse[TodoUpsertSuccessResult]):
    pass


class TodoIdsRequest(BaseModel):
    ids: list[int]

    @field_validator("ids")
    def remove_duplicates(cls, ids):
        if not ids:
            raise PydanticCustomError(
                "empty_list",
                "idsは1件以上指定してください",
            )
        return ids


class Todo(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    todo_id: int
    title: str
    status: bool
    due: date
    detail: str | None = None


class TodoGetResponse(BaseModel):
    # TODO: 将来的にサーバーサイドページングにするときはtotalを追加する
    todos: list[Todo] | list
