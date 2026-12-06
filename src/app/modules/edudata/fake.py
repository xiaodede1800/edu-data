"""Deterministic fake edu-data service for local development and tests.

Business facts live only in edu-data. This fake mirrors the response shapes
needed by the customer-service MVP and is intentionally small.
"""
from __future__ import annotations

import copy
import json
import uuid
from datetime import datetime, timedelta
from typing import Any

from app.modules.edudata.models import EduDataError, Page


def _now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _deep(value: Any) -> Any:
    return copy.deepcopy(value)


class FakeEduData:
    def __init__(self, service_key: str = "demo-service-key") -> None:
        self.service_key = service_key
        self.reset()

    def reset(self) -> None:
        self.users = {
            1001: {"id": 1001, "nickname": "林知夏", "name": "林知夏", "phone": "13866216621",
                   "status": "active", "studentId": 21003, "grade": "高三", "city": "杭州", "learningGoal": "高考冲刺"},
            1002: {"id": 1002, "nickname": "陈嘉禾", "name": "陈嘉禾", "phone": "13912345678",
                   "status": "active", "studentId": 21004, "grade": "在职", "city": "上海", "learningGoal": "职业技能"},
            1003: {"id": 1003, "nickname": "周予安", "name": "周予安", "phone": "13755556666",
                   "status": "active", "studentId": 21005, "grade": "初二", "city": "杭州", "learningGoal": "素质教育"},
            1004: {"id": 1004, "nickname": "停用账号", "name": "停用账号", "phone": "13600000000",
                   "status": "disabled", "studentId": 21006, "grade": "高三", "city": "杭州", "learningGoal": None},
        }
        self.series = [
            {"id": 9001, "title": "高考数学冲刺班", "subtitle": "函数 · 数列 · 解析几何三大专题",
             "category": "高考", "mode": "直播 + 录播", "rating": 4.8, "reviews": 1286,
             "audience": "高三在读，数学基础 90 分以上，希望冲 125+ 的学生",
             "tagline": "面向高三一轮复习后的专题突破，配套 12 套模考卷。", "price": 3999.0},
            {"id": 9002, "title": "Python 全栈工程师", "subtitle": "从语法到独立交付一个 Web 项目",
             "category": "职业技能", "mode": "直播 + 项目实战", "rating": 4.7, "reviews": 862,
             "audience": "有基础电脑操作能力，希望转行或补齐工程能力的在职学习者",
             "tagline": "16 周项目制训练，覆盖 Python、FastAPI、MySQL 与部署。", "price": 4599.0},
            {"id": 9003, "title": "雅思 6.5 直通班", "subtitle": "听说读写四项小班带练",
             "category": "出国留学", "mode": "小班直播", "rating": 4.6, "reviews": 431,
             "audience": "目标 6.5 分，大学英语四级以上水平",
             "tagline": "8 人小班，入学测评后按短板分项训练。", "price": 6880.0},
            {"id": 9004, "title": "少儿编程启蒙", "subtitle": "Scratch 图形化编程 · 12 次直播",
             "category": "素质教育", "mode": "直播 + 作品点评", "rating": 4.9, "reviews": 2041,
             "audience": "小学三年级至六年级，零基础可学",
             "tagline": "从动画故事出发，建立顺序、循环与条件判断思维。", "price": 1980.0},
        ]
        self.cohorts = {
            30001: {"id": 30001, "seriesId": 9001, "name": "2026 春季直播 1 班", "code": "COH-2026S-MATH-01",
                    "startDate": "2026-02-28", "endDate": "2026-06-06", "price": 3999.0,
                    "seats": 60, "remaining": 22, "status": "active", "teacher": "程屿",
                    "schedule": "每周三、周六 19:30–21:30"},
            30002: {"id": 30002, "seriesId": 9001, "name": "2026 春季直播 2 班", "code": "COH-2026S-MATH-02",
                    "startDate": "2026-03-14", "endDate": "2026-06-20", "price": 3999.0,
                    "seats": 60, "remaining": 48, "status": "active", "teacher": "程屿",
                    "schedule": "每周三、周六 19:30–21:30"},
            30011: {"id": 30011, "seriesId": 9002, "name": "2026 春季周末班", "code": "COH-2026S-PY-01",
                    "startDate": "2026-03-07", "endDate": "2026-06-27", "price": 4599.0,
                    "seats": 40, "remaining": 9, "status": "active", "teacher": "沈拓",
                    "schedule": "每周六 09:30–12:30"},
            30021: {"id": 30021, "seriesId": 9003, "name": "2026 寒假集训班", "code": "COH-2026W-IELTS-01",
                    "startDate": "2026-01-18", "endDate": "2026-02-26", "price": 6880.0,
                    "seats": 24, "remaining": 5, "status": "active", "teacher": "梁斯年",
                    "schedule": "每周一至周五 14:00–17:00"},
            30031: {"id": 30031, "seriesId": 9004, "name": "2026 春季周三班", "code": "COH-2026S-SCR-01",
                    "startDate": "2026-03-04", "endDate": "2026-05-27", "price": 1980.0,
                    "seats": 30, "remaining": 17, "status": "active", "teacher": "唐果",
                    "schedule": "每周三 18:30–19:30"},
        }
        self.orders = [
            self._order(70001, "ORD202601010001", 1001, 21003, "paid", "paid", 3999.0,
                        [self._item(71001, 9001, "高考数学冲刺班", 30001, "2026 春季直播 1 班", 3999.0, "paid", 21003, "林知夏")],
                        "问津教育 · 杭州西湖校区", "2026-11-28 20:58:10", "2026-11-28 21:06:42"),
            self._order(70002, "ORD202601010002", 1001, 21003, "paid", "paid", 5989.0,
                        [self._item(71002, 9001, "高考数学冲刺班", 30001, "2026 春季直播 1 班", 3999.0, "paid", 21003, "林知夏"),
                         self._item(71003, 9004, "少儿编程启蒙", 30031, "2026 春季周三班", 1990.0, "paid", 21003, "林知夏")],
                        "问津教育 · 杭州西湖校区", "2026-11-29 10:00:00", "2026-11-29 10:08:00"),
            self._order(70008, "ORD202512150007", 1002, 21004, "completed", "completed", 4599.0,
                        [self._item(71018, 9002, "Python 全栈工程师", 30011, "2026 春季周末班", 4599.0, "completed", 21004, "陈嘉禾")],
                        "问津教育 · 上海徐汇校区", "2025-12-15 10:10:00", "2025-12-15 10:22:08"),
            self._order(70021, "ORD202603080014", 1001, 21003, "unpaid", "unpaid", 1980.0,
                        [self._item(71034, 9004, "少儿编程启蒙", 30031, "2026 春季周三班", 1980.0, "unpaid", 21003, "林知夏")],
                        "问津教育 · 杭州西湖校区", "2026-03-08 09:00:00", None),
            self._order(70031, "ORD202601010099", 1001, 21003, "paid", "paid", 3999.0,
                        [self._item(71041, 9001, "高考数学冲刺班", 30001, "2026 春季直播 1 班", 3999.0, "paid", 21003, "林知夏")],
                        "问津教育 · 宁波校区", "2026-12-01 12:00:00", "2026-12-01 12:06:00"),
            self._order(70032, "ORD202601010099", 1001, 21003, "paid", "paid", 3999.0,
                        [self._item(71042, 9001, "高考数学冲刺班", 30002, "2026 春季直播 2 班", 3999.0, "paid", 21003, "林知夏")],
                        "问津教育 · 温州校区", "2026-12-02 12:00:00", "2026-12-02 12:06:00"),
        ]
        self.my_cohorts = {
            1001: [{"cohortId": 30001, "seriesId": 9001, "seriesName": "高考数学冲刺班",
                    "cohortName": "2026 春季直播 1 班", "orderItemId": 71001, "status": "active",
                    "enrolledAt": "2026-11-28 21:06:42"}],
            1002: [{"cohortId": 30011, "seriesId": 9002, "seriesName": "Python 全栈工程师",
                    "cohortName": "2026 春季周末班", "orderItemId": 71018, "status": "completed",
                    "enrolledAt": "2025-12-15 10:22:08"}],
            1003: [{"cohortId": 30031, "seriesId": 9004, "seriesName": "少儿编程启蒙",
                    "cohortName": "2026 春季周三班", "orderItemId": 71034, "status": "active",
                    "enrolledAt": "2026-03-08 09:01:00"}],
        }
        self.progress = {
            30001: {"cohortId": 30001, "attendance": {"total": 16, "present": 12, "absent": 4},
                    "video": {"completed": 8, "total": 12, "percent": 68, "watchMinutes": 386},
                    "homework": {"submitted": 5, "total": 6, "graded": 4, "overdue": 0},
                    "exam": {"participated": 1, "total": 2, "absent": 0, "pending": 1},
                    "recent": "12-05 · 解析几何第 2 讲 · 观看 46 分钟"},
            30011: {"cohortId": 30011, "attendance": {"total": 16, "present": 15, "absent": 1},
                    "video": {"completed": 11, "total": 12, "percent": 92, "watchMinutes": 740},
                    "homework": {"submitted": 6, "total": 6, "graded": 6, "overdue": 0},
                    "exam": {"participated": 2, "total": 2, "absent": 0, "pending": 0},
                    "recent": "12-04 · FastAPI 项目部署"},
        }
        self.refund_requests: dict[int, dict[str, Any]] = {}
        self.tickets: dict[int, dict[str, Any]] = {}
        self._refund_seq = 88012
        self._ticket_seq = 88001
        self._idempotency: dict[str, dict[str, Any]] = {}
        self._service_key = self.service_key

    @staticmethod
    def _order(order_id, order_no, user_id, student_id, order_status, item_status, amount,
               items, institution, created_at, paid_at) -> dict[str, Any]:
        return {"id": order_id, "orderNo": order_no, "userId": user_id, "studentId": student_id,
                "statusCode": order_status, "payableAmount": amount, "paidAmount": amount if paid_at else 0.0,
                "discountAmount": 0.0, "institutionId": 201 if "杭州" in institution else 202,
                "institutionName": institution, "createdAt": created_at, "paidAt": paid_at, "items": items}

    @staticmethod
    def _item(item_id, series_id, series_name, cohort_id, cohort_name, amount, status, student_id, student_name) -> dict[str, Any]:
        return {"orderItemId": item_id, "seriesId": series_id, "seriesName": series_name,
                "cohortId": cohort_id, "cohortName": cohort_name, "payableAmount": amount,
                "statusCode": status, "studentId": student_id, "studentName": student_name}

    # ---------------- read ----------------
    def get_me(self, user_id: int) -> dict[str, Any]:
        user = self.users.get(user_id)
        if not user or user["status"] != "active":
            raise EduDataError("USER_NOT_FOUND_OR_DISABLED", "用户不存在或已停用", 401)
        return _deep(user)

    def get_student_profile(self, user_id: int) -> dict[str, Any] | None:
        user = self.get_me(user_id)
        return {"studentId": user["studentId"], "userId": user_id, "grade": user["grade"],
                "city": user["city"], "learningGoal": user["learningGoal"]}

    def get_learning_summary(self, user_id: int) -> dict[str, Any]:
        self.get_me(user_id)
        return {"activeCohorts": len([x for x in self.my_cohorts.get(user_id, []) if x["status"] == "active"]),
                "completedCohorts": len([x for x in self.my_cohorts.get(user_id, []) if x["status"] == "completed"]),
                "recent": self.my_cohorts.get(user_id, [])[:3]}

    def list_series(self, keyword: str | None = None, category_id: int | None = None,
                    goal_code: str | None = None, delivery_mode: str | None = None) -> dict[str, Any]:
        rows = _deep(self.series)
        if keyword:
            key = keyword.lower()
            rows = [r for r in rows if key in f"{r['title']} {r['subtitle']} {r['category']}".lower()]
        if category_id is not None:
            rows = [r for r in rows if r["category"] == category_id]
        if delivery_mode:
            rows = [r for r in rows if delivery_mode in r["mode"]]
        for row in rows:
            row["cohorts"] = [c for c in self.cohorts.values() if c["seriesId"] == row["id"]]
        return Page(rows, 1, 20, len(rows)).to_dict()

    def get_series(self, series_id: int, user_id: int | None = None) -> dict[str, Any]:
        row = next((x for x in self.series if x["id"] == series_id), None)
        if not row:
            raise EduDataError("SERIES_NOT_FOUND", "课程不存在", 404)
        result = _deep(row)
        result["cohorts"] = [c for c in self.cohorts.values() if c["seriesId"] == series_id]
        return result

    def list_cohorts(self, series_id: int, user_id: int | None = None) -> list[dict[str, Any]]:
        return _deep([c for c in self.cohorts.values() if c["seriesId"] == series_id])

    def get_cohort(self, cohort_id: int, user_id: int | None = None) -> dict[str, Any]:
        row = self.cohorts.get(cohort_id)
        if not row:
            raise EduDataError("COHORT_NOT_FOUND", "班次不存在", 404)
        return _deep(row)

    def list_my_orders(self, user_id: int, status: str | None = None, order_no: str | None = None,
                       page_no: int = 1, page_size: int = 20) -> dict[str, Any]:
        self.get_me(user_id)
        rows = [o for o in self.orders if o["userId"] == user_id]
        if status:
            rows = [o for o in rows if o["statusCode"] == status]
        if order_no:
            rows = [o for o in rows if o["orderNo"] == order_no]
        rows = sorted(rows, key=lambda x: x["createdAt"], reverse=True)
        return Page(_deep(rows), page_no, page_size, len(rows)).to_dict()

    def get_order(self, user_id: int, order_id: int) -> dict[str, Any]:
        self.get_me(user_id)
        row = next((o for o in self.orders if o["id"] == order_id and o["userId"] == user_id), None)
        if not row:
            raise EduDataError("ORDER_NOT_FOUND", "订单不存在", 404)
        return _deep(row)

    def _order_item(self, user_id: int, order_item_id: int) -> tuple[dict[str, Any], dict[str, Any]]:
        self.get_me(user_id)
        for order in self.orders:
            if order["userId"] != user_id:
                continue
            for item in order["items"]:
                if item["orderItemId"] == order_item_id:
                    return order, item
        raise EduDataError("ORDER_ITEM_NOT_FOUND", "订单明细不存在", 404)

    def list_my_cohorts(self, user_id: int, status: str | None = None, keyword: str | None = None,
                        page_no: int = 1, page_size: int = 20) -> dict[str, Any]:
        self.get_me(user_id)
        rows = _deep(self.my_cohorts.get(user_id, []))
        if status:
            rows = [r for r in rows if r["status"] == status]
        if keyword:
            key = keyword.lower()
            rows = [r for r in rows if key in f"{r['seriesName']} {r['cohortName']}".lower()]
        return Page(rows, page_no, page_size, len(rows)).to_dict()

    def get_my_cohort(self, user_id: int, cohort_id: int) -> dict[str, Any]:
        self.get_me(user_id)
        row = next((x for x in self.my_cohorts.get(user_id, []) if x["cohortId"] == cohort_id), None)
        if not row:
            raise EduDataError("COHORT_REL_NOT_FOUND", "没有该班次报名关系", 404)
        return _deep(row)

    def get_cohort_progress(self, user_id: int, cohort_id: int) -> dict[str, Any]:
        self.get_me(user_id)
        if not any(x["cohortId"] == cohort_id for x in self.my_cohorts.get(user_id, [])):
            raise EduDataError("COHORT_REL_NOT_FOUND", "没有该班次报名关系", 404)
        row = self.progress.get(cohort_id)
        if not row:
            raise EduDataError("COHORT_NOT_FOUND", "班次进度不存在", 404)
        return _deep(row)

    def list_cohort_sessions(self, user_id: int, cohort_id: int) -> list[dict[str, Any]]:
        self.get_my_cohort(user_id, cohort_id)
        return [
            {"sessionNo": 16, "topic": "解析几何综合训练", "attendance": "present", "homework": "submitted", "replay": "watched"},
            {"sessionNo": 15, "topic": "圆锥曲线定值问题", "attendance": "present", "homework": "submitted", "replay": "watched"},
            {"sessionNo": 14, "topic": "数列与不等式", "attendance": "absent", "homework": "submitted", "replay": "unwatched"},
            {"sessionNo": 13, "topic": "函数与导数专题", "attendance": "present", "homework": "graded", "replay": "watched"},
        ]

    def get_refund_eligibility(self, user_id: int, order_item_id: int) -> dict[str, Any]:
        order, item = self._order_item(user_id, order_item_id)
        refunded = 0.0
        pending = 0.0
        for refund in self.refund_requests.values():
            if refund["userId"] == user_id and refund["orderItemId"] == order_item_id:
                if refund["status"] in {"approved", "refunded"}:
                    refunded += refund["applyAmount"]
                elif refund["status"] == "pending":
                    pending += refund["applyAmount"]
        paid = float(item["payableAmount"])
        refundable = max(0.0, paid - refunded - pending)
        has_pending = pending > 0
        reason = None
        if item["statusCode"] not in {"paid", "completed"}:
            reason = "订单明细未支付或已完成退款"
        elif has_pending:
            reason = "已有处理中的退款申请"
        elif refundable <= 0:
            reason = "可退金额为 0"
        return {
            "orderItemId": order_item_id, "orderId": order["id"],
            "orderStatusCode": order["statusCode"], "orderItemStatusCode": item["statusCode"],
            "itemPaidAmount": paid, "refundedAmount": round(refunded, 2), "pendingAmount": round(pending, 2),
            "refundableAmount": round(refundable, 2), "hasPendingRefund": has_pending,
            "allowedRefundTypes": ["personal_reason", "course_unsatisfied", "schedule_conflict", "duplicate_purchase"],
            "ineligibilityReason": reason,
        }

    def list_refund_requests(self, user_id: int, status: str | None = None, order_item_id: int | None = None,
                             page_no: int = 1, page_size: int = 20) -> dict[str, Any]:
        self.get_me(user_id)
        rows = [r for r in self.refund_requests.values() if r["userId"] == user_id]
        if status:
            rows = [r for r in rows if r["status"] == status]
        if order_item_id is not None:
            rows = [r for r in rows if r["orderItemId"] == order_item_id]
        return Page(_deep(rows), page_no, page_size, len(rows)).to_dict()

    def get_refund_request(self, user_id: int, refund_id: int) -> dict[str, Any]:
        self.get_me(user_id)
        row = self.refund_requests.get(refund_id)
        if not row or row["userId"] != user_id:
            raise EduDataError("ORDER_NOT_FOUND", "退款申请不存在", 404)
        return _deep(row)

    def list_service_tickets(self, user_id: int, ticket_type: str | None = None, status: str | None = None,
                             page_no: int = 1, page_size: int = 20) -> dict[str, Any]:
        self.get_me(user_id)
        rows = [t for t in self.tickets.values() if t["userId"] == user_id]
        if ticket_type:
            rows = [t for t in rows if t["ticketType"] == ticket_type]
        if status:
            rows = [t for t in rows if t["status"] == status]
        return Page(_deep(rows), page_no, page_size, len(rows)).to_dict()

    def get_service_ticket(self, user_id: int, ticket_id: int) -> dict[str, Any]:
        self.get_me(user_id)
        row = self.tickets.get(ticket_id)
        if not row or row["userId"] != user_id:
            raise EduDataError("TICKET_NOT_FOUND", "工单不存在", 404)
        return _deep(row)

    def list_ticket_follows(self, user_id: int, ticket_id: int) -> list[dict[str, Any]]:
        self.get_service_ticket(user_id, ticket_id)
        return []

    # ---------------- business object ----------------
    def validate_business_object(self, user_id: int, object_type: str, object_id: Any) -> dict[str, Any]:
        allowed = {"series", "cohort", "order", "refund_request", "ticket"}
        if object_type not in allowed:
            raise EduDataError("INVALID_BUSINESS_OBJECT", "不支持的业务对象类型", 400)
        try:
            oid = int(object_id)
        except (TypeError, ValueError):
            raise EduDataError("INVALID_BUSINESS_OBJECT", "业务对象 ID 无效", 400)
        if object_type == "series":
            if not any(s["id"] == oid for s in self.series):
                raise EduDataError("INVALID_BUSINESS_OBJECT", "课程对象不存在", 404)
            return {"objectType": "series", "objectId": oid, "displayText": self.get_series(oid)["title"]}
        if object_type == "cohort":
            if oid not in self.cohorts:
                raise EduDataError("INVALID_BUSINESS_OBJECT", "班次对象不存在", 404)
            return {"objectType": "cohort", "objectId": oid, "displayText": self.cohorts[oid]["name"]}
        if object_type == "order":
            try:
                order = self.get_order(user_id, oid)
            except EduDataError:
                raise EduDataError("INVALID_BUSINESS_OBJECT", "订单不存在或不属于当前用户", 404)
            return {"objectType": "order", "objectId": oid, "displayText": order["orderNo"]}
        if object_type == "refund_request":
            try:
                refund = self.get_refund_request(user_id, oid)
            except EduDataError:
                raise EduDataError("INVALID_BUSINESS_OBJECT", "退款申请不存在或不属于当前用户", 404)
            return {"objectType": "refund_request", "objectId": oid, "displayText": refund["refundNo"]}
        try:
            ticket = self.get_service_ticket(user_id, oid)
        except EduDataError:
            raise EduDataError("INVALID_BUSINESS_OBJECT", "工单不存在或不属于当前用户", 404)
        return {"objectType": "ticket", "objectId": oid, "displayText": ticket["ticketNo"]}

    # ---------------- writes ----------------
    @staticmethod
    def _hash(payload: dict[str, Any]) -> str:
        return json.dumps(payload, ensure_ascii=False, sort_keys=True)

    def _check_idempotency(self, key: str, payload: dict[str, Any]) -> dict[str, Any] | None:
        if not key:
            return None
        existing = self._idempotency.get(key)
        if not existing:
            return None
        if existing["hash"] != self._hash(payload):
            raise EduDataError("IDEMPOTENCY_CONFLICT", "幂等键对应不同请求", 409)
        return _deep(existing["response"])

    def _save_idempotency(self, key: str, payload: dict[str, Any], response: dict[str, Any]) -> None:
        if key:
            self._idempotency[key] = {"hash": self._hash(payload), "response": _deep(response)}

    def create_refund_request(self, user_id: int, order_item_id: int, idempotency_key: str,
                              refund_type: str, reason: str, amount: float,
                              operator_id: int | None = None) -> dict[str, Any]:
        self.get_me(user_id)
        payload = {"orderItemId": order_item_id, "refundType": refund_type, "reason": reason, "amount": amount}
        existing = self._check_idempotency(idempotency_key, payload)
        if existing:
            return existing
        eligibility = self.get_refund_eligibility(user_id, order_item_id)
        if eligibility["hasPendingRefund"]:
            raise EduDataError("REFUND_IN_PROGRESS", "已有退款申请在处理中", 409)
        if eligibility["ineligibilityReason"]:
            raise EduDataError("ORDER_ITEM_NOT_REFUNDABLE", eligibility["ineligibilityReason"], 400)
        if amount <= 0:
            raise EduDataError("INVALID_REFUND_AMOUNT", "退款金额无效", 400)
        if amount > eligibility["refundableAmount"] + 1e-6:
            raise EduDataError("REFUND_AMOUNT_EXCEEDED", "退款金额超过可退余额", 400)
        self._refund_seq += 1
        refund = {
            "id": self._refund_seq, "refundNo": f"RF20261206{self._refund_seq:04d}",
            "userId": user_id, "orderItemId": order_item_id, "orderId": eligibility["orderId"],
            "refundType": refund_type, "refundReason": reason, "applyAmount": round(float(amount), 2),
            "status": "pending", "statusName": "审核中", "requestedAt": _now(),
            "operatorId": operator_id,
        }
        self.refund_requests[refund["id"]] = refund
        self._save_idempotency(idempotency_key, payload, refund)
        return _deep(refund)

    def create_service_ticket(self, user_id: int, idempotency_key: str, ticket_type: str, source: str,
                              title: str, content: str, student_id: int, order_item_id: int,
                              refund_request_id: int | None = None, operator_id: int | None = None,
                              service_key: str | None = None) -> dict[str, Any]:
        self.get_me(user_id)
        if source == "customer_service" and service_key != self._service_key:
            raise EduDataError("SERVICE_KEY_REQUIRED" if not service_key else "INVALID_SERVICE_KEY",
                               "服务间鉴权失败", 403)
        order, item = self._order_item(user_id, order_item_id)
        if int(student_id) != int(item["studentId"]):
            raise EduDataError("STUDENT_MISMATCH", "学员信息与订单不匹配", 400)
        if ticket_type == "refund" and not refund_request_id:
            raise EduDataError("MISSING_REFUND_REQUEST", "退款类工单必须关联退款申请", 400)
        if ticket_type != "refund" and refund_request_id:
            raise EduDataError("INVALID_TICKET_REFUND_LINK", "非退款工单不能携带退款申请", 400)
        payload = {"ticketType": ticket_type, "title": title, "content": content,
                   "studentId": student_id, "orderItemId": order_item_id, "refundRequestId": refund_request_id}
        existing = self._check_idempotency(idempotency_key, payload)
        if existing:
            return existing
        self._ticket_seq += 1
        ticket = {
            "id": self._ticket_seq, "ticketNo": f"TK20261206{self._ticket_seq:04d}",
            "userId": user_id, "ticketType": ticket_type, "ticketSource": source,
            "title": title, "ticketContent": content, "studentId": student_id,
            "orderItemId": order_item_id, "refundRequestId": refund_request_id,
            "priority": "medium", "status": "pending", "statusName": "待处理",
            "createdAt": _now(), "operatorId": operator_id, "orderNo": order["orderNo"],
        }
        self.tickets[ticket["id"]] = ticket
        self._save_idempotency(idempotency_key, payload, ticket)
        return _deep(ticket)

    def handoff_contact(self) -> str:
        return "400-820-2026（工作日 9:00–21:00）"
