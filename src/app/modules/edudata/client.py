"""HTTP edu-data client and client factory.

The MVP defaults to the deterministic fake. Set EDU_DATA_MODE=http and
EDU_DATA_BASE_URL to use a running edu-data instance.
"""
from __future__ import annotations

from typing import Any

import httpx

from app.config import get_settings
from app.modules.edudata.fake import FakeEduData
from app.modules.edudata.models import EduDataError, Page
from app.observability.context import current_trace_id

_client: Any = None


class HttpEduData:
    def __init__(self) -> None:
        settings = get_settings()
        self.base_url = settings.edu_data_base_url.rstrip("/")
        self.service_key = settings.edu_data_service_key
        self.timeout = max(0.1, settings.edu_data_timeout_ms / 1000)
        self.http = httpx.Client(base_url=self.base_url, timeout=self.timeout)

    def _headers(self, user_id: int, operator_id: int | None = None, idempotency_key: str | None = None) -> dict[str, str]:
        headers = {
            "X-User-Id": str(user_id),
            "X-Request-Id": current_trace_id(),
        }
        if self.service_key:
            headers["X-Service-Key"] = self.service_key
        if operator_id is not None:
            headers["X-Operator-User-Id"] = str(operator_id)
        if idempotency_key:
            headers["Idempotency-Key"] = idempotency_key
        return headers

    def _request(self, method: str, path: str, *, user_id: int, params: dict[str, Any] | None = None,
                 json: dict[str, Any] | None = None, operator_id: int | None = None,
                 idempotency_key: str | None = None) -> Any:
        try:
            response = self.http.request(
                method, path, headers=self._headers(user_id, operator_id, idempotency_key),
                params=params, json=json,
            )
        except httpx.TimeoutException as exc:
            raise EduDataError("CS_BUSINESS_API_TIMEOUT", "业务接口超时", 504, True) from exc
        except httpx.HTTPError as exc:
            raise EduDataError("CS_BUSINESS_API_ERROR", "业务接口不可用", 502) from exc
        try:
            payload = response.json()
        except ValueError:
            raise EduDataError("CS_BUSINESS_API_ERROR", "业务接口返回非 JSON", 502)
        if response.is_error or payload.get("code") not in (0, "0", None):
            code = str(payload.get("code") or "CS_BUSINESS_API_ERROR")
            message = str(payload.get("message") or "业务接口错误")
            raise EduDataError(code, message, response.status_code)
        return payload.get("data")

    # read
    def get_me(self, user_id: int) -> dict[str, Any]:
        return self._request("GET", "/api/v1/me", user_id=user_id)

    def get_student_profile(self, user_id: int) -> dict[str, Any] | None:
        try:
            return self._request("GET", "/api/v1/me/student-profile", user_id=user_id)
        except EduDataError as exc:
            if exc.code == "STUDENT_PROFILE_NOT_FOUND":
                return None
            raise

    def get_learning_summary(self, user_id: int) -> dict[str, Any]:
        return self._request("GET", "/api/v1/me/learning-summary", user_id=user_id)

    def list_series(self, keyword=None, category_id=None, goal_code=None, delivery_mode=None) -> dict[str, Any]:
        params = {k: v for k, v in {"keyword": keyword, "categoryId": category_id,
                                    "learningGoalCode": goal_code, "deliveryModeCode": delivery_mode}.items() if v is not None}
        data = self._request("GET", "/api/v1/series", user_id=0, params=params)
        return data if data else Page([], 1, 20, 0).to_dict()

    def get_series(self, series_id: int, user_id: int | None = None) -> dict[str, Any]:
        return self._request("GET", f"/api/v1/series/{series_id}", user_id=user_id or 0)

    def list_cohorts(self, series_id: int, user_id: int | None = None) -> list[dict[str, Any]]:
        return self._request("GET", f"/api/v1/series/{series_id}/cohorts", user_id=user_id or 0) or []

    def get_cohort(self, cohort_id: int, user_id: int | None = None) -> dict[str, Any]:
        return self._request("GET", f"/api/v1/cohorts/{cohort_id}", user_id=user_id or 0)

    def list_my_orders(self, user_id: int, status=None, order_no=None, page_no=1, page_size=20) -> dict[str, Any]:
        params = {k: v for k, v in {"status": status, "orderNo": order_no,
                                    "pageNo": page_no, "pageSize": page_size}.items() if v is not None}
        return self._request("GET", "/api/v1/orders", user_id=user_id, params=params)

    def get_order(self, user_id: int, order_id: int) -> dict[str, Any]:
        return self._request("GET", f"/api/v1/orders/{order_id}", user_id=user_id)

    def list_my_cohorts(self, user_id: int, status=None, keyword=None, page_no=1, page_size=20) -> dict[str, Any]:
        params = {k: v for k, v in {"status": status, "keyword": keyword,
                                    "pageNo": page_no, "pageSize": page_size}.items() if v is not None}
        return self._request("GET", "/api/v1/me/cohorts", user_id=user_id, params=params)

    def get_my_cohort(self, user_id: int, cohort_id: int) -> dict[str, Any]:
        return self._request("GET", f"/api/v1/me/cohorts/{cohort_id}", user_id=user_id)

    def get_cohort_progress(self, user_id: int, cohort_id: int) -> dict[str, Any]:
        return self._request("GET", f"/api/v1/me/cohorts/{cohort_id}/progress", user_id=user_id)

    def list_cohort_sessions(self, user_id: int, cohort_id: int) -> list[dict[str, Any]]:
        return self._request("GET", f"/api/v1/me/cohorts/{cohort_id}/sessions", user_id=user_id) or []

    def get_refund_eligibility(self, user_id: int, order_item_id: int) -> dict[str, Any]:
        return self._request("GET", f"/api/v1/order-items/{order_item_id}/refund-eligibility", user_id=user_id)

    def list_refund_requests(self, user_id: int, status=None, order_item_id=None, page_no=1, page_size=20) -> dict[str, Any]:
        params = {k: v for k, v in {"status": status, "orderItemId": order_item_id,
                                    "pageNo": page_no, "pageSize": page_size}.items() if v is not None}
        return self._request("GET", "/api/v1/refund-requests", user_id=user_id, params=params)

    def get_refund_request(self, user_id: int, refund_id: int) -> dict[str, Any]:
        return self._request("GET", f"/api/v1/refund-requests/{refund_id}", user_id=user_id)

    def list_service_tickets(self, user_id: int, ticket_type=None, status=None, page_no=1, page_size=20) -> dict[str, Any]:
        params = {k: v for k, v in {"ticketType": ticket_type, "ticketStatus": status,
                                    "pageNo": page_no, "pageSize": page_size}.items() if v is not None}
        return self._request("GET", "/api/v1/service-tickets", user_id=user_id, params=params)

    def get_service_ticket(self, user_id: int, ticket_id: int) -> dict[str, Any]:
        return self._request("GET", f"/api/v1/service-tickets/{ticket_id}", user_id=user_id)

    def list_ticket_follows(self, user_id: int, ticket_id: int) -> list[dict[str, Any]]:
        return self._request("GET", f"/api/v1/service-tickets/{ticket_id}/follow-records", user_id=user_id) or []

    # write
    def create_refund_request(self, user_id: int, order_item_id: int, idempotency_key: str,
                              refund_type: str, reason: str, amount: float,
                              operator_id: int | None = None) -> dict[str, Any]:
        return self._request(
            "POST", f"/api/v1/order-items/{order_item_id}/refund-requests",
            user_id=user_id, operator_id=operator_id, idempotency_key=idempotency_key,
            json={"refundType": refund_type, "refundReason": reason, "applyAmount": amount},
        )

    def create_service_ticket(self, user_id: int, idempotency_key: str, ticket_type: str, source: str,
                              title: str, content: str, student_id: int, order_item_id: int,
                              refund_request_id: int | None = None, operator_id: int | None = None,
                              service_key: str | None = None) -> dict[str, Any]:
        return self._request(
            "POST", "/api/v1/service-tickets",
            user_id=user_id, operator_id=operator_id, idempotency_key=idempotency_key,
            json={"ticketType": ticket_type, "ticketSource": source, "title": title,
                  "ticketContent": content, "studentId": student_id, "orderItemId": order_item_id,
                  "refundRequestId": refund_request_id},
        )

    def validate_business_object(self, user_id: int, object_type: str, object_id: Any) -> dict[str, Any]:
        try:
            oid = int(object_id)
        except (TypeError, ValueError):
            raise EduDataError("INVALID_BUSINESS_OBJECT", "业务对象 ID 无效", 400)
        try:
            if object_type == "series":
                return {"objectType": object_type, "objectId": oid, "displayText": self.get_series(oid).get("title")}
            if object_type == "cohort":
                return {"objectType": object_type, "objectId": oid, "displayText": self.get_cohort(oid).get("name")}
            if object_type == "order":
                return {"objectType": object_type, "objectId": oid, "displayText": self.get_order(user_id, oid).get("orderNo")}
            if object_type == "refund_request":
                return {"objectType": object_type, "objectId": oid, "displayText": self.get_refund_request(user_id, oid).get("refundNo")}
            if object_type == "ticket":
                return {"objectType": object_type, "objectId": oid, "displayText": self.get_service_ticket(user_id, oid).get("ticketNo")}
        except EduDataError:
            raise EduDataError("INVALID_BUSINESS_OBJECT", "业务对象不存在或不属于当前用户", 404)
        raise EduDataError("INVALID_BUSINESS_OBJECT", "不支持的业务对象类型", 400)

    def handoff_contact(self) -> str:
        return "请联系平台客服"


def get_edudata_client():
    global _client
    if _client is None:
        settings = get_settings()
        if settings.edu_data_mode == "http" and settings.edu_data_base_url:
            _client = HttpEduData()
        else:
            _client = FakeEduData(service_key=settings.edu_data_service_key or "demo-service-key")
    return _client


def reset_edudata_client() -> None:
    global _client
    _client = None
