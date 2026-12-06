"""Deterministic fake edu-data client contract tests."""
from __future__ import annotations

import pytest

from app.modules.edudata.fake import FakeEduData
from app.modules.edudata.models import EduDataError


@pytest.fixture()
def fake():
    return FakeEduData()


def test_get_me(fake):
    me = fake.get_me(1001)
    assert me["studentId"] == 21003
    assert me["name"]


def test_get_me_disabled_user(fake):
    with pytest.raises(EduDataError) as info:
        fake.get_me(1004)
    assert info.value.code in {"USER_NOT_FOUND_OR_DISABLED", "USER_DISABLED"}


def test_list_orders_filters_by_user_and_number(fake):
    rows = fake.list_my_orders(1001)["list"]
    assert all(order["userId"] == 1001 for order in rows)
    one = fake.list_my_orders(1001, order_no="ORD202601010001")["list"]
    assert len(one) == 1


def test_cross_user_order_access_is_denied(fake):
    with pytest.raises(EduDataError):
        fake.get_order(1001, 70008)


def test_order_items_have_student(fake):
    order = fake.get_order(1001, 70002)
    assert len(order["items"]) == 2
    assert all(item["studentId"] == 21003 for item in order["items"])


def test_refund_eligibility(fake):
    eligibility = fake.get_refund_eligibility(1001, 71001)
    assert eligibility["refundableAmount"] == 3999.0
    assert eligibility["hasPendingRefund"] is False
    assert "schedule_conflict" in eligibility["allowedRefundTypes"]


def test_unpaid_item_is_not_refundable(fake):
    eligibility = fake.get_refund_eligibility(1001, 71034)
    assert eligibility["ineligibilityReason"]


def test_create_refund_is_idempotent(fake):
    first = fake.create_refund_request(1001, 71001, "k-1", "schedule_conflict", "冲突", 3999.0)
    second = fake.create_refund_request(1001, 71001, "k-1", "schedule_conflict", "冲突", 3999.0)
    assert first["id"] == second["id"]
    assert first["refundNo"].startswith("RF")


def test_idempotency_key_conflict(fake):
    fake.create_refund_request(1001, 71001, "k-2", "schedule_conflict", "冲突", 1000.0)
    with pytest.raises(EduDataError) as info:
        fake.create_refund_request(1001, 71001, "k-2", "personal_reason", "不同", 1000.0)
    assert info.value.code == "IDEMPOTENCY_CONFLICT"


def test_duplicate_pending_refund_is_rejected(fake):
    fake.create_refund_request(1001, 71001, "k-3", "schedule_conflict", "冲突", 1000.0)
    with pytest.raises(EduDataError) as info:
        fake.create_refund_request(1001, 71001, "k-4", "schedule_conflict", "冲突", 1000.0)
    assert info.value.code == "REFUND_IN_PROGRESS"


def test_refund_amount_exceeded(fake):
    with pytest.raises(EduDataError) as info:
        fake.create_refund_request(1001, 71001, "k-5", "schedule_conflict", "冲突", 99999.0)
    assert info.value.code == "REFUND_AMOUNT_EXCEEDED"


def test_create_and_list_ticket(fake):
    ticket = fake.create_service_ticket(
        user_id=1001, idempotency_key="t-1", ticket_type="complaint",
        source="customer_service", title="投诉", content="视频打不开",
        student_id=21003, order_item_id=71001, service_key="demo-service-key",
    )
    assert ticket["ticketNo"].startswith("TK")
    rows = fake.list_service_tickets(1001)["list"]
    assert any(row["id"] == ticket["id"] for row in rows)


def test_ticket_requires_service_key(fake):
    with pytest.raises(EduDataError) as info:
        fake.create_service_ticket(
            user_id=1001, idempotency_key="t-2", ticket_type="complaint",
            source="customer_service", title="投诉", content="视频打不开",
            student_id=21003, order_item_id=71001, service_key="wrong",
        )
    assert info.value.code == "INVALID_SERVICE_KEY"


def test_ticket_student_mismatch(fake):
    with pytest.raises(EduDataError) as info:
        fake.create_service_ticket(
            user_id=1001, idempotency_key="t-3", ticket_type="complaint",
            source="customer_service", title="投诉", content="视频打不开",
            student_id=99999, order_item_id=71001, service_key="demo-service-key",
        )
    assert info.value.code == "STUDENT_MISMATCH"


def test_learning_progress(fake):
    progress = fake.get_cohort_progress(1001, 30001)
    assert progress["attendance"]["total"] > 0
    assert "recent" in progress


def test_validate_business_object(fake):
    validated = fake.validate_business_object(1001, "order", 70001)
    assert validated["displayText"] == "ORD202601010001"
    with pytest.raises(EduDataError):
        fake.validate_business_object(1001, "order", 70008)
    with pytest.raises(EduDataError):
        fake.validate_business_object(1001, "unknown", 1)


def test_handoff_contact(fake):
    assert "400" in fake.handoff_contact()
