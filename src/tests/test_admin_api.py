"""Admin API tests: KB, FAQ, flows, models, metrics, sessions, audit, users."""
from __future__ import annotations

import io

from tests.conftest import admin_auth, auth, new_session

ADMIN = ("jiangwan", "demo2026")
OPERATOR = ("suye", "demo2026")


def test_kb_category_crud(client):
    headers = admin_auth(client, *ADMIN)
    categories = client.get("/api/v1/cs/admin/kb/categories", headers=headers).json()["data"]
    assert any(c["name"] == "退款与售后" for c in categories)

    created = client.post("/api/v1/cs/admin/kb/categories",
                          json={"categoryCode": "test_cat", "categoryName": "测试分类", "sortNo": 99},
                          headers=headers).json()["data"]
    cid = created["id"]
    updated = client.put(f"/api/v1/cs/admin/kb/categories/{cid}",
                         json={"categoryCode": "test_cat", "categoryName": "测试分类改名", "sortNo": 98},
                         headers=headers)
    assert updated.status_code == 200
    deleted = client.delete(f"/api/v1/cs/admin/kb/categories/{cid}", headers=headers)
    assert deleted.status_code == 200
    assert deleted.json()["data"]["deleted"] is True


def test_kb_category_delete_blocked_when_articles_exist(client):
    headers = admin_auth(client, *ADMIN)
    response = client.delete("/api/v1/cs/admin/kb/categories/12", headers=headers)
    assert response.status_code == 422
    assert "不能删除" in response.json()["message"]


def test_kb_article_lifecycle(client):
    headers = admin_auth(client, *ADMIN)
    created = client.post("/api/v1/cs/admin/kb/articles",
                          json={"categoryId": 12, "title": "测试文章", "summary": "摘要",
                                "contentMd": "## 测试正文\n退款测试内容。", "tags": ["测试"]},
                          headers=headers).json()["data"]
    aid = created["id"]
    detail = client.get(f"/api/v1/cs/admin/kb/articles/{aid}", headers=headers).json()["data"]
    assert detail["title"] == "测试文章"
    assert detail["editStatus"] == "draft"

    submitted = client.post(f"/api/v1/cs/admin/kb/articles/{aid}/submit", headers=headers)
    assert submitted.status_code == 200

    published = client.post(f"/api/v1/cs/admin/kb/articles/{aid}/publish", headers=headers)
    assert published.status_code == 200
    version_id = published.json()["data"]["versionId"]

    versions = client.get(f"/api/v1/cs/admin/kb/articles/{aid}/versions", headers=headers).json()["data"]
    assert len(versions) == 1
    assert versions[0]["versionNo"] == 1

    updated = client.put(f"/api/v1/cs/admin/kb/articles/{aid}",
                         json={"contentMd": "## 更新后的正文"}, headers=headers)
    assert updated.status_code == 200

    republished = client.post(f"/api/v1/cs/admin/kb/articles/{aid}/publish", headers=headers)
    assert republished.json()["data"]["versionNo"] == 2

    rolled = client.post(f"/api/v1/cs/admin/kb/articles/{aid}/rollback",
                         json={"versionId": version_id}, headers=headers)
    assert rolled.status_code == 200
    assert rolled.json()["data"]["currentVersionId"] == version_id

    copied = client.post(f"/api/v1/cs/admin/kb/articles/{aid}/copy", headers=headers).json()["data"]
    assert copied["id"] != aid


def test_operator_cannot_publish_article(client):
    admin_headers = admin_auth(client, *ADMIN)
    aid = client.post("/api/v1/cs/admin/kb/articles",
                      json={"categoryId": 12, "title": "运营草稿", "contentMd": "正文"},
                      headers=admin_headers).json()["data"]["id"]
    operator_headers = admin_auth(client, *OPERATOR)
    response = client.post(f"/api/v1/cs/admin/kb/articles/{aid}/publish", headers=operator_headers)
    assert response.status_code == 403


def test_faq_lifecycle_and_export(client):
    headers = admin_auth(client, *ADMIN)
    created = client.post("/api/v1/cs/admin/faqs",
                          json={"categoryId": 12, "question": "测试退款问题？", "answer": "测试答案。",
                                "variants": ["怎么测试退款"], "status": "draft"},
                          headers=headers).json()["data"]
    fid = created["id"]

    listed = client.get("/api/v1/cs/admin/faqs?keyword=测试退款问题", headers=headers).json()["data"]
    assert listed["total"] >= 1

    detail = client.get(f"/api/v1/cs/admin/faqs/{fid}", headers=headers).json()["data"]
    assert detail["variants"] == ["怎么测试退款"]

    updated = client.put(f"/api/v1/cs/admin/faqs/{fid}",
                         json={"variants": ["新问法一", "新问法二"], "priority": 5}, headers=headers)
    assert updated.status_code == 200
    detail = client.get(f"/api/v1/cs/admin/faqs/{fid}", headers=headers).json()["data"]
    assert detail["variants"] == ["新问法一", "新问法二"]

    published = client.post(f"/api/v1/cs/admin/faqs/{fid}/publish", headers=headers)
    assert published.json()["data"]["status"] == "published"

    exported = client.get("/api/v1/cs/admin/faqs/export", headers=headers)
    assert exported.status_code == 200
    assert "text/csv" in exported.headers["content-type"]
    assert "测试退款问题" in exported.text
    assert "attachment" in exported.headers["content-disposition"]

    offline = client.post(f"/api/v1/cs/admin/faqs/{fid}/offline", headers=headers)
    assert offline.json()["data"]["status"] == "offline"

    deleted = client.delete(f"/api/v1/cs/admin/faqs/{fid}", headers=headers)
    assert deleted.json()["data"]["deleted"] is True


def test_faq_import_csv(client):
    headers = admin_auth(client, *ADMIN)
    csv_text = (
        "question,answer,variants,category,status\n"
        "导入测试问题？,导入测试答案。,怎么导入,退款与售后,draft\n"
        "缺答案问题？,,,退款与售后,draft\n"
    )
    response = client.post(
        "/api/v1/cs/admin/faqs/import",
        files={"file": ("faqs.csv", csv_text.encode("utf-8"), "text/csv")},
        headers=headers,
    )
    assert response.status_code == 200
    data = response.json()["data"]
    assert data["success"] == 1
    assert len(data["failed"]) == 1


def test_retrieval_test_endpoint(client):
    headers = admin_auth(client, *OPERATOR)
    response = client.post("/api/v1/cs/admin/retrieval/test",
                           json={"query": "退款多久能到账", "topK": 3}, headers=headers)
    assert response.status_code == 200
    data = response.json()["data"]
    assert data["hits"]
    assert data["degraded"] is True


def test_retrieval_test_requires_query(client):
    headers = admin_auth(client, *OPERATOR)
    response = client.post("/api/v1/cs/admin/retrieval/test", json={}, headers=headers)
    assert response.status_code == 422


def test_flow_lifecycle(client):
    headers = admin_auth(client, *ADMIN)
    flows = client.get("/api/v1/cs/admin/flows", headers=headers).json()["data"]
    assert any(flow["flowCode"] == "refund_request" for flow in flows)

    definition = {"flowCode": "demo_flow", "flowName": "演示流程", "intents": ["chitchat"],
                  "slots": [{"code": "keyword", "required": False, "prompt": "请输入关键词"}],
                  "steps": [{"type": "answer", "label": "回复", "template": "你好"}],
                  "confirmPolicy": "none"}
    created = client.post("/api/v1/cs/admin/flows",
                          json={"flowCode": "demo_flow", "flowName": "演示流程",
                                "intents": ["chitchat"], "definition": definition},
                          headers=headers).json()["data"]
    flow_id = created["id"]

    detail = client.get(f"/api/v1/cs/admin/flows/{flow_id}", headers=headers).json()["data"]
    assert detail["flowCode"] == "demo_flow"

    updated = client.put(f"/api/v1/cs/admin/flows/{flow_id}",
                         json={"flowName": "演示流程 v2",
                               "definition": {**definition, "flowName": "演示流程 v2"}},
                         headers=headers).json()["data"]
    assert updated["versionNo"] == 2

    published = client.post(f"/api/v1/cs/admin/flows/{flow_id}/publish", headers=headers)
    assert published.status_code == 200
    assert published.json()["data"]["status"] == "published"

    tested = client.post(f"/api/v1/cs/admin/flows/{flow_id}/test",
                         json={"input": "你好"}, headers=headers).json()["data"]
    assert tested["wroteBusiness"] is False
    assert tested["steps"]

    duplicate = client.post("/api/v1/cs/admin/flows",
                            json={"flowCode": "demo_flow", "flowName": "重复"}, headers=headers)
    assert duplicate.status_code == 409
    assert duplicate.json()["code"] == "CS_KB_DUPLICATE"


def test_flow_publish_validates_required_prompt(client):
    headers = admin_auth(client, *ADMIN)
    definition = {"flowCode": "bad_flow", "flowName": "坏流程",
                  "slots": [{"code": "x", "required": True}], "steps": []}
    fid = client.post("/api/v1/cs/admin/flows",
                      json={"flowCode": "bad_flow", "flowName": "坏流程", "definition": definition},
                      headers=headers).json()["data"]["id"]
    response = client.post(f"/api/v1/cs/admin/flows/{fid}/publish", headers=headers)
    assert response.status_code == 400
    assert response.json()["code"] == "CS_FLOW_INVALID"


def test_flow_rollback(client):
    headers = admin_auth(client, *ADMIN)
    flows = client.get("/api/v1/cs/admin/flows", headers=headers).json()["data"]
    refund = next(flow for flow in flows if flow["flowCode"] == "refund_request")
    detail = client.get(f"/api/v1/cs/admin/flows/{refund['id']}", headers=headers).json()["data"]
    assert detail["versionNo"] >= 1
    response = client.post(f"/api/v1/cs/admin/flows/{refund['id']}/rollback",
                           json={"versionId": detail["currentVersionId"]}, headers=headers)
    assert response.status_code == 200
    assert response.json()["data"]["currentVersionId"] == detail["currentVersionId"]


def test_model_configs_are_masked(client):
    headers = admin_auth(client, *ADMIN)
    configs = client.get("/api/v1/cs/admin/model-configs", headers=headers).json()["data"]
    assert configs
    assert all(cfg["apiKeyMasked"].startswith("••") for cfg in configs)


def test_model_config_update_and_health(client):
    headers = admin_auth(client, *ADMIN)
    updated = client.put("/api/v1/cs/admin/model-configs",
                         json={"configKey": "llm.chat.default", "apiKey": "sk-demo-test-1234",
                               "modelName": "claude-sonnet-5-5"},
                         headers=headers)
    assert updated.status_code == 200
    configs = client.get("/api/v1/cs/admin/model-configs", headers=headers).json()["data"]
    chat = next(cfg for cfg in configs if cfg["configKey"] == "llm.chat.default")
    assert chat["apiKeyMasked"].endswith("1234")

    health = client.post("/api/v1/cs/admin/model-configs/test",
                         json={"configKey": "llm.chat.default"}, headers=headers).json()["data"]
    assert health["connected"] is True
    assert health["model"]


def test_metrics_overview(client):
    headers = admin_auth(client, *OPERATOR)
    data = client.get("/api/v1/cs/admin/metrics/overview?days=30", headers=headers).json()["data"]
    assert data["range"]["days"] == 30
    assert "trend" in data
    assert "intentDistribution" in data
    assert "recentHandoffs" in data


def test_admin_session_list_and_traces(client):
    student = new_session(client)
    from tests.conftest import send

    send(client, student, "帮我查一下订单 ORD202601010001")
    headers = admin_auth(client, *ADMIN)
    listed = client.get("/api/v1/cs/admin/sessions", headers=headers).json()["data"]
    assert listed["total"] >= 1
    target = next(row for row in listed["list"] if row["sessionId"] == student["sessionId"])

    traces = client.get(f"/api/v1/cs/admin/sessions/{target['sessionId']}/traces",
                        headers=headers).json()["data"]
    assert traces["messages"]
    assert traces["intents"]
    assert traces["tasks"]


def test_admin_session_delete_is_soft(client):
    student = new_session(client)
    headers = admin_auth(client, *ADMIN)
    response = client.delete(f"/api/v1/cs/admin/sessions/{student['sessionId']}", headers=headers)
    assert response.status_code == 200
    assert response.json()["data"]["deleted"] is True
    student_view = client.get(f"/api/v1/cs/sessions/{student['sessionId']}",
                              headers=auth(student["sessionToken"]))
    assert student_view.status_code == 404


def test_handoff_list(client):
    student = new_session(client)
    client.post(f"/api/v1/cs/sessions/{student['sessionId']}/handoff",
                json={"reason": "列表测试"}, headers=auth(student["sessionToken"]))
    headers = admin_auth(client, *OPERATOR)
    rows = client.get("/api/v1/cs/admin/handoffs", headers=headers).json()["data"]
    assert any(row["reason"] == "列表测试" for row in rows)


def test_audit_logs_capture_admin_actions(client):
    client.post("/api/v1/cs/admin/auth/login", json={"username": "jiangwan", "password": "bad"})
    headers = admin_auth(client, *ADMIN)
    data = client.get("/api/v1/cs/admin/audit-logs?result=denied", headers=headers).json()["data"]
    assert data["total"] >= 1
    assert data["list"]


def test_admin_users_lifecycle(client):
    headers = admin_auth(client, *ADMIN)
    users = client.get("/api/v1/cs/admin/users", headers=headers).json()["data"]
    assert any(user["role"] == "auditor" for user in users)

    created = client.post("/api/v1/cs/admin/users",
                          json={"username": "test_operator", "displayName": "测试运营",
                                "role": "operator", "password": "demo2026"},
                          headers=headers)
    assert created.status_code == 200
    uid = created.json()["data"]["id"]

    duplicate = client.post("/api/v1/cs/admin/users",
                            json={"username": "test_operator", "displayName": "重复"},
                            headers=headers)
    assert duplicate.status_code == 409

    invalid_role = client.post("/api/v1/cs/admin/users",
                               json={"username": "test_bad", "displayName": "坏角色", "role": "root"},
                               headers=headers)
    assert invalid_role.status_code == 422

    updated = client.put(f"/api/v1/cs/admin/users/{uid}",
                         json={"displayName": "测试运营改名", "status": "disabled"}, headers=headers)
    assert updated.status_code == 200
    users = client.get("/api/v1/cs/admin/users", headers=headers).json()["data"]
    row = next(user for user in users if user["id"] == uid)
    assert row["displayName"] == "测试运营改名"
    assert row["status"] == "disabled"


def test_operator_cannot_manage_users(client):
    headers = admin_auth(client, *OPERATOR)
    response = client.get("/api/v1/cs/admin/users", headers=headers)
    assert response.status_code == 403
