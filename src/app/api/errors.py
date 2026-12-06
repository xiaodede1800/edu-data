"""Typed application errors and the PRD error-code registry."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class ErrorSpec:
    http_status: int
    message: str
    retryable: bool = False


ERRORS: dict[str, ErrorSpec] = {
    # shared / auth
    "CS_UNAUTHORIZED": ErrorSpec(401, "未登录或登录已失效"),
    "CS_FORBIDDEN": ErrorSpec(403, "没有权限执行该操作"),
    "CS_ACCOUNT_LOCKED": ErrorSpec(423, "账号暂时锁定，请稍后再试"),
    "CS_ADMIN_LOGIN_FAILED": ErrorSpec(401, "用户名或密码不正确"),
    "CS_RATE_LIMITED": ErrorSpec(429, "请求过于频繁，请稍后再试", retryable=True),
    "CS_VALIDATION_ERROR": ErrorSpec(422, "请求参数校验失败"),
    # session
    "CS_SESSION_NOT_FOUND": ErrorSpec(404, "会话不存在或已失效"),
    "CS_SESSION_CLOSED": ErrorSpec(409, "会话已结束，请新建会话"),
    "CS_MESSAGE_TOO_LONG": ErrorSpec(400, "消息不能超过 2000 字"),
    "CS_DUPLICATE_MESSAGE": ErrorSpec(409, "重复消息且内容不一致"),
    "CS_INVALID_MESSAGE_TYPE": ErrorSpec(400, "暂不支持这种消息类型"),
    "CS_INVALID_BUSINESS_OBJECT": ErrorSpec(400, "业务对象无效或不属于当前用户"),
    # task
    "CS_TASK_NOT_FOUND": ErrorSpec(404, "任务不存在"),
    "CS_TASK_NOT_CANCELLABLE": ErrorSpec(409, "任务正在执行，暂时不能取消"),
    "CS_TASK_STACK_FULL": ErrorSpec(409, "当前暂存任务已达上限，请先完成或取消一个任务"),
    # business
    "CS_ORDER_NOT_FOUND": ErrorSpec(200, "没查到这笔订单，请核对订单号"),
    "CS_COHORT_NOT_FOUND": ErrorSpec(200, "没查到这个班次"),
    "CS_ORDER_ITEM_NOT_FOUND": ErrorSpec(200, "没找到这笔订单明细"),
    "CS_TICKET_NOT_FOUND": ErrorSpec(200, "没查到这个工单"),
    "CS_REFUND_NOT_ALLOWED": ErrorSpec(200, "该课程当前不可退款"),
    "CS_REFUND_IN_PROGRESS": ErrorSpec(200, "该订单已有退款申请在处理中"),
    "CS_REFUND_AMOUNT_EXCEEDED": ErrorSpec(200, "申请金额超过可退余额"),
    "CS_REFUND_REQUIRED": ErrorSpec(200, "退款类工单需要先生成退款申请"),
    "CS_STUDENT_MISMATCH": ErrorSpec(200, "学员信息与订单不匹配"),
    "CS_BUSINESS_API_TIMEOUT": ErrorSpec(502, "系统繁忙，请稍后再试", retryable=True),
    "CS_BUSINESS_API_ERROR": ErrorSpec(502, "系统繁忙，请稍后再试"),
    "CS_SERVICE_AUTH_FAILED": ErrorSpec(502, "系统暂时无法代提交，请稍后再试"),
    "CS_IDEMPOTENCY_CONFLICT": ErrorSpec(409, "请求重复且内容不一致"),
    # llm / content
    "CS_LLM_TIMEOUT": ErrorSpec(504, "回答生成超时，请稍后再试", retryable=True),
    "CS_LLM_UNAVAILABLE": ErrorSpec(503, "回答服务暂时不可用"),
    "CS_LLM_INVALID_OUTPUT": ErrorSpec(502, "回答服务返回了无法识别的结果"),
    "CS_KB_DUPLICATE": ErrorSpec(409, "知识库或 FAQ 已存在"),
    "CS_FLOW_INVALID": ErrorSpec(400, "流程定义校验失败"),
    "CS_FLOW_NOT_PUBLISHED": ErrorSpec(409, "流程尚未发布"),
    "CS_FILE_INVALID": ErrorSpec(400, "导入文件格式错误"),
    "CS_INTERNAL_ERROR": ErrorSpec(500, "系统内部错误"),
}


def spec_for(code: str) -> ErrorSpec:
    return ERRORS.get(code, ErrorSpec(500, "系统内部错误"))


@dataclass
class AppError(Exception):
    code: str
    message: str | None = None
    data: Any = None
    http_status: int | None = None
    retryable: bool | None = None

    def __post_init__(self) -> None:
        spec = spec_for(self.code)
        if self.message is None:
            self.message = spec.message
        if self.http_status is None:
            self.http_status = spec.http_status
        if self.retryable is None:
            self.retryable = spec.retryable
        super().__init__(self.message)

    def to_dict(self, trace_id: str | None = None) -> dict[str, Any]:
        body: dict[str, Any] = {
            "code": self.code,
            "message": self.message,
            "retryable": bool(self.retryable),
            "data": self.data,
        }
        if trace_id:
            body["traceId"] = trace_id
        return body


def app_error(code: str, message: str | None = None, data: Any = None) -> AppError:
    return AppError(code=code, message=message, data=data)
