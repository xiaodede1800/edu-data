"""Admin API: login/RBAC, KB/FAQ, flows, models, metrics, sessions, audit, users."""
from __future__ import annotations

import csv
import io
import json
from datetime import datetime, timedelta
from typing import Any

import bcrypt
from fastapi import APIRouter, Depends, File, Header, Request, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.deps import CurrentAdmin, client_ip, get_current_admin, get_db, require_roles
from app.api.envelope import ok
from app.api.errors import AppError
from app.config import get_settings
from app.core.crypto import encrypt_secret, mask_secret
from app.db import dump_json, fetch_all, fetch_one, load_json, now_str
from app.modules.llm.gateway import get_llm_gateway
from app.modules.retrieval.service import RetrievalService
from app.modules.session.tokens import AdminTokenService
from app.observability.audit import audit, query_audit
from app.observability.logging import mask_pii

router = APIRouter(prefix="/api/v1/cs/admin", tags=["admin"])

DEFAULT_PASSWORD = "demo2026"


# ---------------------------------------------------------------------------
# Request models
# ---------------------------------------------------------------------------
class LoginRequest(BaseModel):
    username: str
    password: str


class CategoryIn(BaseModel):
    parentId: int | None = None
    categoryCode: str
    categoryName: str
    sortNo: int = 0


class ArticleIn(BaseModel):
    categoryId: int
    title: str
    summary: str | None = None
    contentMd: str = ""
    tags: list[str] = []
    effectiveFrom: str | None = None
    effectiveTo: str | None = None


class ArticleUpdate(BaseModel):
    categoryId: int | None = None
    title: str | None = None
    summary: str | None = None
    contentMd: str | None = None
    tags: list[str] | None = None
    effectiveFrom: str | None = None
    effectiveTo: str | None = None


class FaqIn(BaseModel):
    categoryId: int
    question: str
    answer: str
    variants: list[str] = []
    priority: int = 0
    status: str = "draft"
    effectiveFrom: str | None = None
    effectiveTo: str | None = None


class FaqUpdate(BaseModel):
    categoryId: int | None = None
    question: str | None = None
    answer: str | None = None
    variants: list[str] | None = None
    priority: int | None = None
    status: str | None = None
    effectiveFrom: str | None = None
    effectiveTo: str | None = None


class FlowIn(BaseModel):
    flowCode: str
    flowName: str
    intents: list[str] = []
    definition: dict[str, Any] | None = None
    writeOperation: bool = False


class FlowUpdate(BaseModel):
    flowName: str | None = None
    intents: list[str] | None = None
    definition: dict[str, Any] | None = None
    writeOperation: bool | None = None


class FlowTestIn(BaseModel):
    input: str = "我要退款"


class ModelUpdate(BaseModel):
    provider: str | None = None
    baseUrl: str | None = None
    modelName: str | None = None
    apiKey: str | None = None
    params: dict[str, Any] | None = None
    timeoutMs: int | None = None
    status: str | None = None


class AdminUserIn(BaseModel):
    username: str
    displayName: str
    role: str = "operator"
    password: str = DEFAULT_PASSWORD
    eduStaffId: int | None = None


class AdminUserUpdate(BaseModel):
    displayName: str | None = None
    role: str | None = None
    password: str | None = None
    status: str | None = None
    eduStaffId: int | None = None


class UserStatusIn(BaseModel):
    status: str


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _meta(request: Request) -> tuple[str | None, str | None]:
    return client_ip(request), request.headers.get("user-agent")


def _admin_public(row: dict[str, Any]) -> dict[str, Any]:
    return {"id": row["id"], "username": row["username"], "displayName": row["display_name"],
            "role": row["role"], "status": row["status"], "eduStaffId": row.get("edu_staff_id"),
            "lastLoginAt": row.get("last_login_at")}


def _must(row: dict[str, Any] | None, code: str = "CS_VALIDATION_ERROR") -> dict[str, Any]:
    if not row:
        raise AppError(code)
    return row


def _normalize_question(value: str) -> str:
    import re
    return re.sub(r"[\s，。！？、,.!?：:；;]", "", value or "").lower()


def _category_id(db: Session, category_id: int) -> dict[str, Any]:
    row = fetch_one(db, "SELECT * FROM cs_kb_category WHERE id = :id AND yn = 1", {"id": category_id})
    if not row:
        raise AppError("CS_VALIDATION_ERROR", "分类不存在")
    return row


def _article_row(db: Session, article_id: int) -> dict[str, Any]:
    row = fetch_one(
        db,
        """SELECT a.*, c.category_name, u.display_name AS updated_by_name
           FROM cs_kb_article a
           JOIN cs_kb_category c ON c.id = a.category_id
           LEFT JOIN cs_admin_user u ON u.id = a.updated_by
           WHERE a.id = :id AND a.yn = 1""",
        {"id": article_id},
    )
    return _must(row, "CS_KB_DUPLICATE")


def _article_public(row: dict[str, Any]) -> dict[str, Any]:
    submitted = bool(row.get("submitted_at")) and row["edit_status"] == "draft"
    status = "submitted" if submitted else row["edit_status"]
    return {
        "id": row["id"], "title": row["title"], "summary": row.get("summary"),
        "categoryId": row["category_id"], "category": row.get("category_name"),
        "contentMd": row.get("content_md"), "tags": load_json(row.get("tags_json"), []),
        "status": status, "editStatus": row["edit_status"], "scope": row["scope"],
        "currentVersionId": row.get("current_version_id"),
        "effectiveFrom": row.get("effective_from"), "effectiveTo": row.get("effective_to"),
        "indexStatus": row["index_status"], "submittedAt": row.get("submitted_at"),
        "lastPublishedAt": row.get("last_published_at"), "updatedAt": row.get("updated_at"),
        "author": row.get("updated_by_name"), "yn": row["yn"],
    }


def _version_no(db: Session, article_id: int) -> int:
    row = fetch_one(db, "SELECT MAX(version_no) AS n FROM cs_kb_article_version WHERE article_id = :id", {"id": article_id})
    return int((row or {}).get("n") or 0) + 1


def _flow_definition(db: Session, flow_id: int) -> dict[str, Any] | None:
    row = fetch_one(
        db,
        """SELECT v.* FROM cs_flow_definition d
           JOIN cs_flow_version v ON v.id = d.current_version_id
           WHERE d.id = :id""",
        {"id": flow_id},
    )
    if row:
        row["definition"] = load_json(row["definition_json"], {})
    return row


def _flow_latest_version(db: Session, flow_id: int) -> dict[str, Any] | None:
    row = fetch_one(
        db,
        "SELECT * FROM cs_flow_version WHERE flow_id = :id ORDER BY version_no DESC LIMIT 1",
        {"id": flow_id},
    )
    if row:
        row["definition"] = load_json(row["definition_json"], {})
    return row


# ---------------------------------------------------------------------------
# Auth
# ---------------------------------------------------------------------------
@router.post("/auth/login")
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    row = fetch_one(db, "SELECT * FROM cs_admin_user WHERE username = :u COLLATE NOCASE", {"u": payload.username})
    ip, ua = _meta(request)
    if not row:
        audit(db, admin_user_id=None, action="后台登录", target_type="admin_user", target_id=payload.username,
              result="denied", error_message="账号不存在", ip=ip, user_agent=ua)
        db.commit()
        raise AppError("CS_ADMIN_LOGIN_FAILED")
    if row["status"] != "active":
        audit(db, admin_user_id=row["id"], action="后台登录", target_type="admin_user", target_id=row["username"],
              result="denied", error_message="账号已停用", ip=ip, user_agent=ua)
        db.commit()
        raise AppError("CS_ADMIN_LOGIN_FAILED", "账号已停用")
    if row.get("locked_until") and row["locked_until"] > now_str():
        raise AppError("CS_ACCOUNT_LOCKED")
    if not bcrypt.checkpw(payload.password.encode("utf-8"), row["password_hash"].encode("utf-8")):
        failures = int(row["failed_login_count"] or 0) + 1
        locked_until = None
        settings = get_settings()
        if failures >= settings.cs_admin_login_max_failures:
            locked_until = (datetime.now() + timedelta(minutes=settings.cs_admin_login_lock_minutes)).strftime("%Y-%m-%d %H:%M:%S")
        db.execute(text("""UPDATE cs_admin_user SET failed_login_count = :n, locked_until = :locked, updated_at = :now
                           WHERE id = :id"""), {"n": failures, "locked": locked_until, "now": now_str(), "id": row["id"]})
        audit(db, admin_user_id=row["id"], action="后台登录", target_type="admin_user", target_id=row["username"],
              result="denied", error_message="密码错误", ip=ip, user_agent=ua)
        db.commit()
        raise AppError("CS_ACCOUNT_LOCKED" if locked_until else "CS_ADMIN_LOGIN_FAILED")
    db.execute(text("""UPDATE cs_admin_user SET failed_login_count = 0, locked_until = NULL,
                       last_login_at = :now, last_login_ip = :ip, updated_at = :now WHERE id = :id"""),
               {"now": now_str(), "ip": ip, "id": row["id"]})
    audit(db, admin_user_id=row["id"], action="后台登录", target_type="admin_user", target_id=row["username"],
          result="success", ip=ip, user_agent=ua)
    db.commit()
    token = AdminTokenService().issue(int(row["id"]), row["role"])
    return ok({"token": token, "admin": _admin_public(row)})


@router.post("/auth/logout")
def logout(admin: CurrentAdmin = Depends(get_current_admin)):
    return ok({"loggedOut": True})


@router.get("/me")
def me(admin: CurrentAdmin = Depends(get_current_admin), db: Session = Depends(get_db)):
    row = fetch_one(db, "SELECT * FROM cs_admin_user WHERE id = :id", {"id": admin.admin_id})
    return ok(_admin_public(_must(row)))


# ---------------------------------------------------------------------------
# KB categories / articles
# ---------------------------------------------------------------------------
@router.get("/kb/categories")
def list_categories(admin: CurrentAdmin = Depends(require_roles("admin", "operator")), db: Session = Depends(get_db)):
    rows = fetch_all(db, """SELECT c.*, (SELECT COUNT(*) FROM cs_kb_article a WHERE a.category_id = c.id AND a.yn = 1) AS article_count
                            FROM cs_kb_category c WHERE c.yn = 1 ORDER BY c.sort_no, c.id""")
    return ok([{"id": r["id"], "parentId": r["parent_id"], "code": r["category_code"],
                "name": r["category_name"], "scope": r["scope"], "sortNo": r["sort_no"],
                "count": r["article_count"]} for r in rows])


@router.post("/kb/categories")
def create_category(payload: CategoryIn, request: Request,
                    admin: CurrentAdmin = Depends(require_roles("admin", "operator")),
                    db: Session = Depends(get_db)):
    db.execute(text("""INSERT INTO cs_kb_category
                       (parent_id, category_code, category_name, scope, institution_id, sort_no, yn, created_at, updated_at)
                       VALUES (:parent, :code, :name, 'platform', 0, :sort, 1, :now, :now)"""),
               {"parent": payload.parentId, "code": payload.categoryCode, "name": payload.categoryName,
                "sort": payload.sortNo, "now": now_str()})
    cid = int(db.execute(text("SELECT last_insert_rowid()")).scalar_one())
    audit(db, admin_user_id=admin.admin_id, action="新建知识分类", target_type="kb_category", target_id=str(cid),
          after=payload.model_dump(), ip=client_ip(request), user_agent=request.headers.get("user-agent"))
    db.commit()
    return ok({"id": cid})


@router.put("/kb/categories/{category_id}")
def update_category(category_id: int, payload: CategoryIn, request: Request,
                    admin: CurrentAdmin = Depends(require_roles("admin", "operator")),
                    db: Session = Depends(get_db)):
    before = _category_id(db, category_id)
    db.execute(text("""UPDATE cs_kb_category SET parent_id = :parent, category_code = :code, category_name = :name,
                       sort_no = :sort, updated_at = :now WHERE id = :id"""),
               {"parent": payload.parentId, "code": payload.categoryCode, "name": payload.categoryName,
                "sort": payload.sortNo, "now": now_str(), "id": category_id})
    audit(db, admin_user_id=admin.admin_id, action="编辑知识分类", target_type="kb_category", target_id=str(category_id),
          before=before, after=payload.model_dump(), ip=client_ip(request), user_agent=request.headers.get("user-agent"))
    db.commit()
    return ok({"id": category_id})


@router.delete("/kb/categories/{category_id}")
def delete_category(category_id: int, request: Request,
                    admin: CurrentAdmin = Depends(require_roles("admin", "operator")),
                    db: Session = Depends(get_db)):
    _category_id(db, category_id)
    children = fetch_one(db, "SELECT COUNT(*) AS n FROM cs_kb_category WHERE parent_id = :id AND yn = 1", {"id": category_id})
    articles = fetch_one(db, "SELECT COUNT(*) AS n FROM cs_kb_article WHERE category_id = :id AND yn = 1", {"id": category_id})
    if (children and children["n"]) or (articles and articles["n"]):
        raise AppError("CS_VALIDATION_ERROR", "有子分类或文章时不能删除分类")
    db.execute(text("UPDATE cs_kb_category SET yn = 0, updated_at = :now WHERE id = :id"),
               {"now": now_str(), "id": category_id})
    audit(db, admin_user_id=admin.admin_id, action="删除知识分类", target_type="kb_category", target_id=str(category_id),
          result="success", ip=client_ip(request), user_agent=request.headers.get("user-agent"))
    db.commit()
    return ok({"id": category_id, "deleted": True})


@router.get("/kb/articles")
def list_articles(admin: CurrentAdmin = Depends(require_roles("admin", "operator")), db: Session = Depends(get_db),
                  status: str | None = None, categoryId: int | None = None, keyword: str | None = None,
                  pageNo: int = 1, pageSize: int = 20):
    pageNo, pageSize = max(1, pageNo), max(1, min(pageSize, 100))
    clauses = ["a.yn = 1"]
    params: dict[str, Any] = {"limit": pageSize, "offset": (pageNo - 1) * pageSize}
    if status:
        if status == "submitted":
            clauses.append("a.edit_status = 'draft' AND a.submitted_at IS NOT NULL")
        else:
            clauses.append("a.edit_status = :status")
            params["status"] = status
    if categoryId is not None:
        clauses.append("a.category_id = :category_id")
        params["category_id"] = categoryId
    if keyword:
        clauses.append("(a.title LIKE '%' || :keyword || '%' OR a.summary LIKE '%' || :keyword || '%')")
        params["keyword"] = keyword
    where = " AND ".join(clauses)
    rows = fetch_all(
        db,
        f"""SELECT a.*, c.category_name, u.display_name AS updated_by_name
            FROM cs_kb_article a JOIN cs_kb_category c ON c.id = a.category_id
            LEFT JOIN cs_admin_user u ON u.id = a.updated_by
            WHERE {where} ORDER BY a.updated_at DESC, a.id DESC LIMIT :limit OFFSET :offset""",
        params,
    )
    total = fetch_one(db, f"SELECT COUNT(*) AS n FROM cs_kb_article a WHERE {where}", params)
    return ok({"list": [_article_public(r) for r in rows], "pageNo": pageNo, "pageSize": pageSize,
               "total": total["n"] if total else 0})


@router.post("/kb/articles")
def create_article(payload: ArticleIn, request: Request,
                   admin: CurrentAdmin = Depends(require_roles("admin", "operator")),
                   db: Session = Depends(get_db)):
    _category_id(db, payload.categoryId)
    if not payload.title.strip():
        raise AppError("CS_VALIDATION_ERROR", "标题不能为空")
    db.execute(text("""INSERT INTO cs_kb_article
        (category_id, scope, institution_id, title, summary, content_md, tags_json, edit_status,
         effective_from, effective_to, index_status, created_by, updated_by, yn, created_at, updated_at)
        VALUES (:cat, 'platform', 0, :title, :summary, :content, :tags, 'draft',
                :from, :to, 'pending', :admin, :admin, 1, :now, :now)"""),
        {"cat": payload.categoryId, "title": payload.title, "summary": payload.summary,
         "content": payload.contentMd, "tags": dump_json(payload.tags), "from": payload.effectiveFrom,
         "to": payload.effectiveTo, "admin": admin.admin_id, "now": now_str()})
    aid = int(db.execute(text("SELECT last_insert_rowid()")).scalar_one())
    audit(db, admin_user_id=admin.admin_id, action="新建知识文章", target_type="kb_article", target_id=str(aid),
          after=payload.model_dump(), ip=client_ip(request), user_agent=request.headers.get("user-agent"))
    db.commit()
    return ok({"id": aid})


@router.get("/kb/articles/{article_id}")
def get_article(article_id: int, admin: CurrentAdmin = Depends(require_roles("admin", "operator")),
                db: Session = Depends(get_db)):
    return ok(_article_public(_article_row(db, article_id)))


@router.put("/kb/articles/{article_id}")
def update_article(article_id: int, payload: ArticleUpdate, request: Request,
                   admin: CurrentAdmin = Depends(require_roles("admin", "operator")),
                   db: Session = Depends(get_db)):
    before = _article_row(db, article_id)
    fields = ["updated_by = :admin", "updated_at = :now"]
    params: dict[str, Any] = {"admin": admin.admin_id, "now": now_str(), "id": article_id}
    for field, column in (("categoryId", "category_id"), ("title", "title"), ("summary", "summary"),
                          ("contentMd", "content_md"), ("effectiveFrom", "effective_from"),
                          ("effectiveTo", "effective_to")):
        value = getattr(payload, field)
        if value is not None:
            fields.append(f"{column} = :{field}")
            params[field] = value
    if payload.tags is not None:
        fields.append("tags_json = :tags")
        params["tags"] = dump_json(payload.tags)
    if payload.categoryId is not None:
        _category_id(db, payload.categoryId)
    db.execute(text(f"UPDATE cs_kb_article SET {', '.join(fields)} WHERE id = :id"), params)
    audit(db, admin_user_id=admin.admin_id, action="编辑知识文章", target_type="kb_article", target_id=str(article_id),
          before=before, after=payload.model_dump(exclude_none=True), ip=client_ip(request),
          user_agent=request.headers.get("user-agent"))
    db.commit()
    return ok(_article_public(_article_row(db, article_id)))


@router.post("/kb/articles/{article_id}/submit")
def submit_article(article_id: int, request: Request,
                   admin: CurrentAdmin = Depends(require_roles("admin", "operator")),
                   db: Session = Depends(get_db)):
    _article_row(db, article_id)
    db.execute(text("""UPDATE cs_kb_article SET submitted_at = :now, submitted_by = :admin, updated_at = :now
                       WHERE id = :id"""), {"now": now_str(), "admin": admin.admin_id, "id": article_id})
    audit(db, admin_user_id=admin.admin_id, action="提交发布", target_type="kb_article", target_id=str(article_id),
          before={"edit_status": "draft"}, after={"edit_status": "submitted"},
          ip=client_ip(request), user_agent=request.headers.get("user-agent"))
    db.commit()
    return ok(_article_public(_article_row(db, article_id)))


@router.post("/kb/articles/{article_id}/publish")
def publish_article(article_id: int, request: Request,
                    admin: CurrentAdmin = Depends(require_roles("admin")), db: Session = Depends(get_db)):
    row = _article_row(db, article_id)
    if not row["title"].strip() or not row["content_md"].strip():
        raise AppError("CS_VALIDATION_ERROR", "标题和正文不能为空")
    version_no = _version_no(db, article_id)
    db.execute(text("""INSERT INTO cs_kb_article_version
        (article_id, version_no, title, summary, content_md, tags_json, change_note, created_by, created_at)
        VALUES (:aid, :vno, :title, :summary, :content, :tags, :note, :admin, :now)"""),
        {"aid": article_id, "vno": version_no, "title": row["title"], "summary": row.get("summary"),
         "content": row["content_md"], "tags": row.get("tags_json") or "[]",
         "note": "通过后台发布", "admin": admin.admin_id, "now": now_str()})
    version_id = int(db.execute(text("SELECT last_insert_rowid()")).scalar_one())
    db.execute(text("""UPDATE cs_kb_article SET edit_status = 'published', current_version_id = :vid,
                       index_status = 'indexed', last_published_at = :now, submitted_at = NULL,
                       submitted_by = NULL, updated_at = :now WHERE id = :id"""),
               {"vid": version_id, "now": now_str(), "id": article_id})
    audit(db, admin_user_id=admin.admin_id, action="发布知识库文章", target_type="kb_article", target_id=str(article_id),
          before={"edit_status": row["edit_status"], "current_version_id": row.get("current_version_id")},
          after={"edit_status": "published", "current_version_id": version_id, "versionNo": version_no},
          ip=client_ip(request), user_agent=request.headers.get("user-agent"))
    db.commit()
    return ok({"id": article_id, "versionId": version_id, "versionNo": version_no, "indexStatus": "indexed"})


@router.post("/kb/articles/{article_id}/offline")
def offline_article(article_id: int, request: Request,
                    admin: CurrentAdmin = Depends(require_roles("admin")), db: Session = Depends(get_db)):
    row = _article_row(db, article_id)
    db.execute(text("UPDATE cs_kb_article SET edit_status = 'offline', updated_at = :now WHERE id = :id"),
               {"now": now_str(), "id": article_id})
    audit(db, admin_user_id=admin.admin_id, action="下架知识库文章", target_type="kb_article", target_id=str(article_id),
          before={"edit_status": row["edit_status"]}, after={"edit_status": "offline"},
          ip=client_ip(request), user_agent=request.headers.get("user-agent"))
    db.commit()
    return ok({"id": article_id, "status": "offline"})


@router.get("/kb/articles/{article_id}/versions")
def article_versions(article_id: int, admin: CurrentAdmin = Depends(require_roles("admin", "operator")),
                     db: Session = Depends(get_db)):
    rows = fetch_all(db, "SELECT * FROM cs_kb_article_version WHERE article_id = :id ORDER BY version_no DESC",
                     {"id": article_id})
    return ok([{"id": r["id"], "versionNo": r["version_no"], "title": r["title"],
                "changeNote": r["change_note"], "createdBy": r["created_by"], "createdAt": r["created_at"]}
               for r in rows])


@router.post("/kb/articles/{article_id}/rollback")
def rollback_article(article_id: int, payload: dict[str, Any], request: Request,
                     admin: CurrentAdmin = Depends(require_roles("admin")), db: Session = Depends(get_db)):
    version_id = payload.get("versionId")
    version = _must(fetch_one(db, "SELECT * FROM cs_kb_article_version WHERE id = :id AND article_id = :aid",
                              {"id": version_id, "aid": article_id}), "CS_VALIDATION_ERROR")
    db.execute(text("""UPDATE cs_kb_article SET current_version_id = :vid, edit_status = 'published',
                       index_status = 'indexed', updated_at = :now WHERE id = :id"""),
               {"vid": version_id, "now": now_str(), "id": article_id})
    audit(db, admin_user_id=admin.admin_id, action="回滚知识库文章", target_type="kb_article", target_id=str(article_id),
          after={"currentVersionId": version_id}, ip=client_ip(request), user_agent=request.headers.get("user-agent"))
    db.commit()
    return ok({"id": article_id, "currentVersionId": version_id})


@router.post("/kb/articles/{article_id}/copy")
def copy_article(article_id: int, request: Request,
                 admin: CurrentAdmin = Depends(require_roles("admin", "operator")), db: Session = Depends(get_db)):
    row = _article_row(db, article_id)
    db.execute(text("""INSERT INTO cs_kb_article
        (category_id, scope, institution_id, title, summary, content_md, tags_json, edit_status,
         effective_from, effective_to, index_status, created_by, updated_by, yn, created_at, updated_at)
        VALUES (:cat, 'platform', 0, :title, :summary, :content, :tags, 'draft',
                :from, :to, 'pending', :admin, :admin, 1, :now, :now)"""),
        {"cat": row["category_id"], "title": row["title"] + "（副本）", "summary": row.get("summary"),
         "content": row["content_md"], "tags": row.get("tags_json") or "[]", "from": row.get("effective_from"),
         "to": row.get("effective_to"), "admin": admin.admin_id, "now": now_str()})
    new_id = int(db.execute(text("SELECT last_insert_rowid()")).scalar_one())
    audit(db, admin_user_id=admin.admin_id, action="复制知识文章", target_type="kb_article", target_id=str(new_id),
          before={"sourceId": article_id}, after={"title": row["title"] + "（副本）"},
          ip=client_ip(request), user_agent=request.headers.get("user-agent"))
    db.commit()
    return ok({"id": new_id})


# ---------------------------------------------------------------------------
# FAQ
# ---------------------------------------------------------------------------
def _faq_public(row: dict[str, Any], variants: list[str] | None = None) -> dict[str, Any]:
    return {"id": row["id"], "scope": row["scope"], "categoryId": row["category_id"],
            "question": row["question"], "normalizedQuestion": row.get("normalized_question"),
            "answer": row["answer"], "priority": row["priority"], "status": row["status"],
            "effectiveFrom": row.get("effective_from"), "effectiveTo": row.get("effective_to"),
            "updatedAt": row.get("updated_at"), "variants": variants or []}


def _faq_variants(db: Session, faq_id: int) -> list[str]:
    return [r["variant_text"] for r in fetch_all(
        db, "SELECT variant_text FROM cs_faq_variant WHERE faq_id = :id AND yn = 1 ORDER BY id", {"id": faq_id})]


@router.get("/faqs")
def list_faqs(admin: CurrentAdmin = Depends(require_roles("admin", "operator")), db: Session = Depends(get_db),
              status: str | None = None, keyword: str | None = None, pageNo: int = 1, pageSize: int = 20):
    pageNo, pageSize = max(1, pageNo), max(1, min(pageSize, 100))
    clauses = ["yn = 1"]
    params: dict[str, Any] = {"limit": pageSize, "offset": (pageNo - 1) * pageSize}
    if status:
        clauses.append("status = :status")
        params["status"] = status
    if keyword:
        clauses.append("(question LIKE '%' || :kw || '%' OR answer LIKE '%' || :kw || '%')")
        params["kw"] = keyword
    where = " AND ".join(clauses)
    rows = fetch_all(db, f"SELECT * FROM cs_faq WHERE {where} ORDER BY priority DESC, updated_at DESC LIMIT :limit OFFSET :offset", params)
    total = fetch_one(db, f"SELECT COUNT(*) AS n FROM cs_faq WHERE {where}", params)
    return ok({"list": [_faq_public(r, _faq_variants(db, r["id"])) for r in rows],
               "pageNo": pageNo, "pageSize": pageSize, "total": total["n"] if total else 0})


@router.post("/faqs")
def create_faq(payload: FaqIn, request: Request,
               admin: CurrentAdmin = Depends(require_roles("admin", "operator")), db: Session = Depends(get_db)):
    _category_id(db, payload.categoryId)
    db.execute(text("""INSERT INTO cs_faq
        (scope, institution_id, category_id, question, normalized_question, answer, priority, status,
         effective_from, effective_to, created_by, updated_by, yn, created_at, updated_at)
        VALUES ('platform', 0, :cat, :question, :normalized, :answer, :priority, :status,
                :from, :to, :admin, :admin, 1, :now, :now)"""),
        {"cat": payload.categoryId, "question": payload.question, "normalized": _normalize_question(payload.question),
         "answer": payload.answer, "priority": payload.priority, "status": payload.status,
         "from": payload.effectiveFrom, "to": payload.effectiveTo, "admin": admin.admin_id, "now": now_str()})
    fid = int(db.execute(text("SELECT last_insert_rowid()")).scalar_one())
    for variant in dict.fromkeys(payload.variants):
        if variant.strip():
            db.execute(text("""INSERT OR IGNORE INTO cs_faq_variant
                (faq_id, variant_text, normalized_text, yn, created_at, updated_at)
                VALUES (:fid, :text, :norm, 1, :now, :now)"""),
                {"fid": fid, "text": variant.strip(), "norm": _normalize_question(variant), "now": now_str()})
    audit(db, admin_user_id=admin.admin_id, action="新建 FAQ", target_type="faq", target_id=str(fid),
          after=payload.model_dump(), ip=client_ip(request), user_agent=request.headers.get("user-agent"))
    db.commit()
    return ok({"id": fid})


@router.get("/faqs/export")
def export_faqs(admin: CurrentAdmin = Depends(require_roles("admin", "operator")), db: Session = Depends(get_db)):
    rows = fetch_all(db, "SELECT * FROM cs_faq WHERE yn = 1 ORDER BY id")
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["question", "answer", "variants", "category", "status"])
    for row in rows:
        cat = fetch_one(db, "SELECT category_name FROM cs_kb_category WHERE id = :id", {"id": row["category_id"]})
        writer.writerow([row["question"], row["answer"], "，".join(_faq_variants(db, row["id"])),
                         (cat or {}).get("category_name", ""), row["status"]])
    return Response(content="﻿" + output.getvalue(), media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": "attachment; filename=faqs.csv"})


@router.get("/faqs/{faq_id}")
def get_faq(faq_id: int, admin: CurrentAdmin = Depends(require_roles("admin", "operator")),
            db: Session = Depends(get_db)):
    row = _must(fetch_one(db, "SELECT * FROM cs_faq WHERE id = :id AND yn = 1", {"id": faq_id}))
    return ok(_faq_public(row, _faq_variants(db, faq_id)))


@router.put("/faqs/{faq_id}")
def update_faq(faq_id: int, payload: FaqUpdate, request: Request,
               admin: CurrentAdmin = Depends(require_roles("admin", "operator")), db: Session = Depends(get_db)):
    before = _must(fetch_one(db, "SELECT * FROM cs_faq WHERE id = :id AND yn = 1", {"id": faq_id}))
    fields = ["updated_by = :admin", "updated_at = :now"]
    params: dict[str, Any] = {"admin": admin.admin_id, "now": now_str(), "id": faq_id}
    for field, column in (("categoryId", "category_id"), ("question", "question"), ("answer", "answer"),
                          ("priority", "priority"), ("status", "status"), ("effectiveFrom", "effective_from"),
                          ("effectiveTo", "effective_to")):
        value = getattr(payload, field)
        if value is not None:
            fields.append(f"{column} = :{field}")
            params[field] = value
            if field == "question":
                fields.append("normalized_question = :normalized")
                params["normalized"] = _normalize_question(value)
    db.execute(text(f"UPDATE cs_faq SET {', '.join(fields)} WHERE id = :id"), params)
    if payload.variants is not None:
        db.execute(text("UPDATE cs_faq_variant SET yn = 0, updated_at = :now WHERE faq_id = :id"),
                   {"now": now_str(), "id": faq_id})
        for variant in dict.fromkeys(payload.variants):
            if variant.strip():
                db.execute(text("""INSERT INTO cs_faq_variant (faq_id, variant_text, normalized_text, yn, created_at, updated_at)
                                   VALUES (:fid, :text, :norm, 1, :now, :now)"""),
                           {"fid": faq_id, "text": variant.strip(), "norm": _normalize_question(variant), "now": now_str()})
    audit(db, admin_user_id=admin.admin_id, action="编辑 FAQ", target_type="faq", target_id=str(faq_id),
          before=before, after=payload.model_dump(exclude_none=True), ip=client_ip(request),
          user_agent=request.headers.get("user-agent"))
    db.commit()
    return ok({"id": faq_id})


@router.delete("/faqs/{faq_id}")
def delete_faq(faq_id: int, request: Request,
               admin: CurrentAdmin = Depends(require_roles("admin", "operator")), db: Session = Depends(get_db)):
    before = _must(fetch_one(db, "SELECT * FROM cs_faq WHERE id = :id AND yn = 1", {"id": faq_id}))
    db.execute(text("UPDATE cs_faq SET yn = 0, updated_at = :now WHERE id = :id"), {"now": now_str(), "id": faq_id})
    db.execute(text("UPDATE cs_faq_variant SET yn = 0, updated_at = :now WHERE faq_id = :id"),
               {"now": now_str(), "id": faq_id})
    audit(db, admin_user_id=admin.admin_id, action="删除 FAQ", target_type="faq", target_id=str(faq_id),
          before=before, result="success", ip=client_ip(request), user_agent=request.headers.get("user-agent"))
    db.commit()
    return ok({"id": faq_id, "deleted": True})


@router.post("/faqs/{faq_id}/publish")
def publish_faq(faq_id: int, request: Request,
                admin: CurrentAdmin = Depends(require_roles("admin")), db: Session = Depends(get_db)):
    row = _must(fetch_one(db, "SELECT * FROM cs_faq WHERE id = :id AND yn = 1", {"id": faq_id}))
    db.execute(text("UPDATE cs_faq SET status = 'published', updated_by = :admin, updated_at = :now WHERE id = :id"),
               {"admin": admin.admin_id, "now": now_str(), "id": faq_id})
    audit(db, admin_user_id=admin.admin_id, action="发布 FAQ", target_type="faq", target_id=str(faq_id),
          before={"status": row["status"]}, after={"status": "published"},
          ip=client_ip(request), user_agent=request.headers.get("user-agent"))
    db.commit()
    return ok({"id": faq_id, "status": "published"})


@router.post("/faqs/{faq_id}/offline")
def offline_faq(faq_id: int, request: Request,
                admin: CurrentAdmin = Depends(require_roles("admin")), db: Session = Depends(get_db)):
    row = _must(fetch_one(db, "SELECT * FROM cs_faq WHERE id = :id AND yn = 1", {"id": faq_id}))
    db.execute(text("UPDATE cs_faq SET status = 'offline', updated_by = :admin, updated_at = :now WHERE id = :id"),
               {"admin": admin.admin_id, "now": now_str(), "id": faq_id})
    audit(db, admin_user_id=admin.admin_id, action="下架 FAQ", target_type="faq", target_id=str(faq_id),
          before={"status": row["status"]}, after={"status": "offline"},
          ip=client_ip(request), user_agent=request.headers.get("user-agent"))
    db.commit()
    return ok({"id": faq_id, "status": "offline"})


@router.post("/faqs/import")
async def import_faqs(request: Request, file: UploadFile = File(...),
                      admin: CurrentAdmin = Depends(require_roles("admin", "operator")),
                      db: Session = Depends(get_db)):
    raw = (await file.read()).decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(raw))
    success, failed = 0, []
    for index, row in enumerate(reader, start=2):
        question = (row.get("question") or "").strip()
        answer = (row.get("answer") or "").strip()
        category_name = (row.get("category") or "").strip()
        if not question or not answer:
            failed.append({"row": index, "reason": "question/answer 不能为空"})
            continue
        category = fetch_one(db, "SELECT id FROM cs_kb_category WHERE category_name = :name AND yn = 1",
                             {"name": category_name})
        if not category:
            failed.append({"row": index, "reason": f"分类不存在：{category_name}"})
            continue
        try:
            db.execute(text("""INSERT INTO cs_faq
                (scope, institution_id, category_id, question, normalized_question, answer, priority, status,
                 created_by, updated_by, yn, created_at, updated_at)
                VALUES ('platform', 0, :cat, :q, :nq, :a, 0, 'draft', :admin, :admin, 1, :now, :now)"""),
                {"cat": category["id"], "q": question, "nq": _normalize_question(question),
                 "a": answer, "admin": admin.admin_id, "now": now_str()})
            fid = int(db.execute(text("SELECT last_insert_rowid()")).scalar_one())
            for variant in (row.get("variants") or "").replace("，", ",").split(","):
                if variant.strip():
                    db.execute(text("""INSERT OR IGNORE INTO cs_faq_variant
                        (faq_id, variant_text, normalized_text, yn, created_at, updated_at)
                        VALUES (:fid, :text, :norm, 1, :now, :now)"""),
                        {"fid": fid, "text": variant.strip(), "norm": _normalize_question(variant), "now": now_str()})
            success += 1
        except Exception as exc:  # noqa: BLE001
            failed.append({"row": index, "reason": str(exc)[:120]})
    result = "partial" if success and failed else "success" if success else "denied"
    audit(db, admin_user_id=admin.admin_id, action="导入 FAQ（CSV）", target_type="faq_import",
          target_id=file.filename, result=result, after={"success": success, "failed": len(failed)},
          error_message=None if not failed else f"{len(failed)} 行失败",
          ip=client_ip(request), user_agent=request.headers.get("user-agent"))
    db.commit()
    return ok({"success": success, "failed": failed})


@router.post("/retrieval/test")
def retrieval_test(payload: dict[str, Any], admin: CurrentAdmin = Depends(require_roles("admin", "operator", "auditor")),
                   db: Session = Depends(get_db)):
    query = str(payload.get("query") or "").strip()
    if not query:
        raise AppError("CS_VALIDATION_ERROR", "query 不能为空")
    top_k = int(payload.get("topK") or 5)
    return ok(RetrievalService(db).search_test(query, top_k=top_k, status=payload.get("status")))


# ---------------------------------------------------------------------------
# Flows
# ---------------------------------------------------------------------------
@router.get("/flows")
def list_flows(admin: CurrentAdmin = Depends(require_roles("admin", "operator")), db: Session = Depends(get_db)):
    rows = fetch_all(db, """SELECT d.*, v.version_no, v.definition_json
                            FROM cs_flow_definition d LEFT JOIN cs_flow_version v ON v.id = d.current_version_id
                            WHERE d.yn = 1 ORDER BY d.id""")
    data = []
    for r in rows:
        definition = load_json(r.get("definition_json"), {})
        data.append({"id": r["id"], "flowCode": r["flow_code"], "flowName": r["flow_name"],
                     "status": r["status"], "version": f"v{r['version_no']}" if r.get("version_no") else "—",
                     "intents": definition.get("intents", []), "writeOperation": bool(r["write_operation"]),
                     "updatedAt": r["updated_at"], "definition": definition})
    return ok(data)


@router.post("/flows")
def create_flow(payload: FlowIn, request: Request,
                admin: CurrentAdmin = Depends(require_roles("admin", "operator")), db: Session = Depends(get_db)):
    if fetch_one(db, "SELECT id FROM cs_flow_definition WHERE flow_code = :code", {"code": payload.flowCode}):
        raise AppError("CS_KB_DUPLICATE", "流程编码已存在")
    definition = payload.definition or {"flowCode": payload.flowCode, "flowName": payload.flowName,
                                        "intents": payload.intents, "slots": [], "steps": [],
                                        "confirmPolicy": "none"}
    db.execute(text("""INSERT INTO cs_flow_definition
        (flow_code, flow_name, status, current_version_id, write_operation, created_by, yn, created_at, updated_at)
        VALUES (:code, :name, 'draft', NULL, :write, :admin, 1, :now, :now)"""),
        {"code": payload.flowCode, "name": payload.flowName, "write": 1 if payload.writeOperation else 0,
         "admin": admin.admin_id, "now": now_str()})
    fid = int(db.execute(text("SELECT last_insert_rowid()")).scalar_one())
    db.execute(text("""INSERT INTO cs_flow_version (flow_id, version_no, definition_json, change_note, published_at, published_by, created_at)
                       VALUES (:fid, 1, :definition, '初始草稿', :now, :admin, :now)"""),
               {"fid": fid, "definition": dump_json(definition), "now": now_str(), "admin": admin.admin_id})
    audit(db, admin_user_id=admin.admin_id, action="新建任务流程", target_type="flow", target_id=str(fid),
          after={"flowCode": payload.flowCode}, ip=client_ip(request), user_agent=request.headers.get("user-agent"))
    db.commit()
    return ok({"id": fid})


@router.get("/flows/{flow_id}")
def get_flow(flow_id: int, admin: CurrentAdmin = Depends(require_roles("admin", "operator")),
             db: Session = Depends(get_db)):
    row = _must(fetch_one(db, "SELECT * FROM cs_flow_definition WHERE id = :id AND yn = 1", {"id": flow_id}))
    version = _flow_latest_version(db, flow_id)
    return ok({"id": row["id"], "flowCode": row["flow_code"], "flowName": row["flow_name"],
               "status": row["status"], "writeOperation": bool(row["write_operation"]),
               "currentVersionId": row["current_version_id"],
               "versionNo": version["version_no"] if version else None,
               "definition": version["definition"] if version else {}})


@router.put("/flows/{flow_id}")
def update_flow(flow_id: int, payload: FlowUpdate, request: Request,
                admin: CurrentAdmin = Depends(require_roles("admin", "operator")), db: Session = Depends(get_db)):
    row = _must(fetch_one(db, "SELECT * FROM cs_flow_definition WHERE id = :id AND yn = 1", {"id": flow_id}))
    latest = _flow_latest_version(db, flow_id)
    definition = payload.definition or (latest["definition"] if latest else {})
    if payload.intents is not None:
        definition["intents"] = payload.intents
    if payload.flowName is not None:
        definition["flowName"] = payload.flowName
    version_no = (latest["version_no"] + 1) if latest else 1
    db.execute(text("""INSERT INTO cs_flow_version (flow_id, version_no, definition_json, change_note, published_at, published_by, created_at)
                       VALUES (:fid, :vno, :definition, '后台编辑草稿', :now, :admin, :now)"""),
               {"fid": flow_id, "vno": version_no, "definition": dump_json(definition), "now": now_str(),
                "admin": admin.admin_id})
    if payload.flowName or payload.writeOperation is not None:
        db.execute(text("""UPDATE cs_flow_definition SET flow_name = COALESCE(:name, flow_name),
                           write_operation = COALESCE(:write, write_operation), updated_at = :now WHERE id = :id"""),
                   {"name": payload.flowName, "write": 1 if payload.writeOperation is True else 0 if payload.writeOperation is False else None,
                    "now": now_str(), "id": flow_id})
    audit(db, admin_user_id=admin.admin_id, action="编辑任务流程", target_type="flow", target_id=str(flow_id),
          before={"version": latest["version_no"] if latest else None}, after={"versionNo": version_no},
          ip=client_ip(request), user_agent=request.headers.get("user-agent"))
    db.commit()
    return ok({"id": flow_id, "versionNo": version_no, "definition": definition})


@router.post("/flows/{flow_id}/publish")
def publish_flow(flow_id: int, request: Request,
                 admin: CurrentAdmin = Depends(require_roles("admin")), db: Session = Depends(get_db)):
    row = _must(fetch_one(db, "SELECT * FROM cs_flow_definition WHERE id = :id AND yn = 1", {"id": flow_id}))
    latest = _flow_latest_version(db, flow_id)
    if not latest:
        raise AppError("CS_FLOW_INVALID", "流程没有可发布的版本")
    definition = latest["definition"]
    if not definition.get("flowCode") or not definition.get("flowName"):
        raise AppError("CS_FLOW_INVALID", "流程定义缺少 flowCode/flowName")
    for slot in definition.get("slots", []):
        if slot.get("required") and not slot.get("prompt"):
            raise AppError("CS_FLOW_INVALID", f"必填槽位 {slot.get('code')} 缺少追问话术")
    db.execute(text("""UPDATE cs_flow_definition SET status = 'published', current_version_id = :vid,
                       updated_at = :now WHERE id = :id"""),
               {"vid": latest["id"], "now": now_str(), "id": flow_id})
    audit(db, admin_user_id=admin.admin_id, action="发布任务流程", target_type="flow", target_id=row["flow_code"],
          before={"status": row["status"]}, after={"status": "published", "versionId": latest["id"]},
          ip=client_ip(request), user_agent=request.headers.get("user-agent"))
    db.commit()
    return ok({"id": flow_id, "versionId": latest["id"], "versionNo": latest["version_no"], "status": "published"})


@router.post("/flows/{flow_id}/rollback")
def rollback_flow(flow_id: int, payload: dict[str, Any], request: Request,
                  admin: CurrentAdmin = Depends(require_roles("admin")), db: Session = Depends(get_db)):
    version_id = payload.get("versionId")
    version = _must(fetch_one(db, "SELECT * FROM cs_flow_version WHERE id = :vid AND flow_id = :fid",
                              {"vid": version_id, "fid": flow_id}), "CS_FLOW_INVALID")
    db.execute(text("""UPDATE cs_flow_definition SET current_version_id = :vid, status = 'published',
                       updated_at = :now WHERE id = :id"""), {"vid": version_id, "now": now_str(), "id": flow_id})
    audit(db, admin_user_id=admin.admin_id, action="回滚任务流程", target_type="flow", target_id=str(flow_id),
          after={"versionId": version_id}, ip=client_ip(request), user_agent=request.headers.get("user-agent"))
    db.commit()
    return ok({"id": flow_id, "currentVersionId": version_id, "versionNo": version["version_no"]})


@router.post("/flows/{flow_id}/test")
def test_flow(flow_id: int, payload: FlowTestIn,
              admin: CurrentAdmin = Depends(require_roles("admin", "operator")), db: Session = Depends(get_db)):
    row = _must(fetch_one(db, "SELECT * FROM cs_flow_definition WHERE id = :id AND yn = 1", {"id": flow_id}))
    version = _flow_latest_version(db, flow_id)
    steps = [{"name": "测试模式", "detail": "不调用真实写接口", "status": "ok", "ms": 0}]
    for step in (version["definition"].get("steps", []) if version else []):
        steps.append({"name": step.get("label") or step.get("type"),
                      "detail": step.get("binding") or step.get("slot") or step.get("template") or "",
                      "status": "mock" if step.get("write") else "ok", "ms": 0})
    return ok({"flowCode": row["flow_code"], "input": payload.input, "mode": "test",
               "steps": steps, "wroteBusiness": False})


# ---------------------------------------------------------------------------
# Models
# ---------------------------------------------------------------------------
@router.get("/model-configs")
def list_model_configs(admin: CurrentAdmin = Depends(require_roles("admin")), db: Session = Depends(get_db)):
    rows = fetch_all(db, "SELECT * FROM cs_model_config ORDER BY id")
    data = []
    for r in rows:
        data.append({"configKey": r["config_key"], "configType": r["config_type"], "provider": r["provider"],
                     "baseUrl": r["base_url"], "modelName": r["model_name"],
                     "apiKeyMasked": mask_secret(r.get("api_key_cipher")),
                     "params": load_json(r.get("params_json"), {}), "timeoutMs": r["timeout_ms"],
                     "status": r["status"], "lastTestStatus": r["last_test_status"],
                     "lastTestLatencyMs": r.get("last_test_latency_ms")})
    return ok(data)


@router.put("/model-configs")
def update_model_config(payload: dict[str, Any], request: Request,
                        admin: CurrentAdmin = Depends(require_roles("admin")), db: Session = Depends(get_db)):
    config_key = payload.get("configKey")
    row = _must(fetch_one(db, "SELECT * FROM cs_model_config WHERE config_key = :key", {"key": config_key}))
    fields = ["updated_by = :admin", "updated_at = :now"]
    params: dict[str, Any] = {"admin": admin.admin_id, "now": now_str(), "key": config_key}
    mapping = {"provider": "provider", "baseUrl": "base_url", "modelName": "model_name",
               "timeoutMs": "timeout_ms", "status": "status"}
    for key, column in mapping.items():
        if payload.get(key) is not None:
            fields.append(f"{column} = :{key}")
            params[key] = payload[key]
    if payload.get("params") is not None:
        fields.append("params_json = :params")
        params["params"] = dump_json(payload["params"])
    if payload.get("apiKey"):
        fields.append("api_key_cipher = :cipher")
        params["cipher"] = encrypt_secret(str(payload["apiKey"]))
    db.execute(text(f"UPDATE cs_model_config SET {', '.join(fields)} WHERE config_key = :key"), params)
    audit(db, admin_user_id=admin.admin_id, action="更新模型配置", target_type="model_config",
          target_id=config_key, before={"model": row["model_name"]},
          after={"model": payload.get("modelName", row["model_name"]), "apiKey": "已更新" if payload.get("apiKey") else "未变更"},
          ip=client_ip(request), user_agent=request.headers.get("user-agent"))
    db.commit()
    return ok({"configKey": config_key})


@router.post("/model-configs/test")
def test_model_config(payload: dict[str, Any], admin: CurrentAdmin = Depends(require_roles("admin"))):
    config_key = payload.get("configKey") or "llm.chat.default"
    result = get_llm_gateway().check_health(config_key)
    return ok(result)


# ---------------------------------------------------------------------------
# Metrics / sessions / handoffs / audit / users
# ---------------------------------------------------------------------------
@router.get("/metrics/overview")
def metrics_overview(days: int = 7, admin: CurrentAdmin = Depends(require_roles("admin", "operator", "auditor")),
                     db: Session = Depends(get_db)):
    days = max(1, min(days, 90))
    from app.db import today_str
    from datetime import datetime as _dt, timedelta as _td
    start = (_dt.strptime(today_str(), "%Y-%m-%d") - _td(days=days - 1)).strftime("%Y-%m-%d")
    rows = fetch_all(db, """SELECT metric_date, metric_key, dimension_name, dimension_value, metric_value, sample_count
                            FROM cs_metric_daily WHERE metric_date >= :start ORDER BY metric_date""", {"start": start})
    by_key: dict[str, list[dict[str, Any]]] = {}
    for r in rows:
        if r["dimension_name"] == "all":
            by_key.setdefault(r["metric_key"], []).append(r)
    def latest(key: str, default: float = 0.0) -> float:
        values = by_key.get(key, [])
        return float(values[-1]["metric_value"]) if values else default
    def total(key: str) -> int:
        return int(sum(float(x["metric_value"]) for x in by_key.get(key, [])))
    trend = [{"date": r["metric_date"][5:], "sessions": int(r["metric_value"])} for r in by_key.get("sessions_total", [])]
    intents = [r for r in rows if r["metric_key"] == "intent_sessions_total"]
    if not intents:
        intent_rows = fetch_all(db, """SELECT chosen_intent AS name, COUNT(*) AS count FROM cs_intent_log
                                       GROUP BY chosen_intent ORDER BY count DESC""")
        intents = [{"dimension_value": r["name"], "metric_value": r["count"]} for r in intent_rows]
    handoff_reasons = [r for r in rows if r["metric_key"] == "handoff_reasons_total"]
    task_types = [r for r in rows if r["metric_key"] == "task_completion_rate" and r["dimension_name"] == "task_type"]
    recent = fetch_all(db, """SELECT id, handoff_no, session_id, reason, ticket_no, status, created_at
                              FROM cs_handoff_record ORDER BY created_at DESC LIMIT 5""")
    return ok({
        "range": {"days": days, "start": start, "end": today_str()},
        "sessions": total("sessions_total"), "messages": total("messages_total"),
        "activeUsers": total("active_users"),
        "containment": latest("containment_rate"), "taskCompletion": latest("task_completion_rate"),
        "handoffRate": latest("handoff_rate"), "firstTokenP95": latest("first_token_p95_ms"),
        "e2eP95": latest("e2e_p95_ms"), "csat": latest("csat_avg"),
        "faqHitRate": latest("faq_hit_rate"), "trend": trend,
        "intentDistribution": [{"name": r["dimension_value"], "count": int(r["metric_value"])}
                               for r in sorted(intents, key=lambda x: -x["metric_value"])],
        "taskCompletionByType": [{"name": r["dimension_value"], "pct": float(r["metric_value"]), "count": r["sample_count"]}
                                 for r in task_types],
        "handoffReasons": [{"name": r["dimension_value"], "count": int(r["metric_value"])}
                           for r in sorted(handoff_reasons, key=lambda x: -x["metric_value"])],
        "recentHandoffs": [{"handoffNo": r["handoff_no"], "sessionId": r["session_id"], "reason": r["reason"],
                            "ticketNo": r["ticket_no"], "status": r["status"], "createdAt": r["created_at"]}
                           for r in recent],
    })


@router.get("/sessions")
def admin_sessions(admin: CurrentAdmin = Depends(require_roles("admin", "operator", "auditor")),
                   db: Session = Depends(get_db), status: str | None = None, handoff: str | None = None,
                   keyword: str | None = None, pageNo: int = 1, pageSize: int = 20):
    pageNo, pageSize = max(1, pageNo), max(1, min(pageSize, 100))
    clauses = ["s.yn = 1"]
    params: dict[str, Any] = {"limit": pageSize, "offset": (pageNo - 1) * pageSize}
    if status:
        clauses.append("s.status = :status")
        params["status"] = status
    if handoff:
        clauses.append("s.handoff_status = :handoff")
        params["handoff"] = handoff
    if keyword:
        clauses.append("(s.session_no LIKE '%' || :keyword || '%' OR CAST(s.user_id AS TEXT) LIKE '%' || :keyword || '%')")
        params["keyword"] = keyword
    where = " AND ".join(clauses)
    rows = fetch_all(db, f"""SELECT s.*, (SELECT COUNT(*) FROM cs_message m WHERE m.session_id = s.id AND m.yn = 1) AS message_count
                             FROM cs_session s WHERE {where} ORDER BY s.created_at DESC LIMIT :limit OFFSET :offset""", params)
    total = fetch_one(db, f"SELECT COUNT(*) AS n FROM cs_session s WHERE {where}", params)
    data = []
    for r in rows:
        intent = fetch_one(db, """SELECT chosen_intent FROM cs_intent_log WHERE session_id = :sid
                                  ORDER BY id DESC LIMIT 1""", {"sid": r["id"]})
        data.append({"sessionId": r["id"], "sessionNo": r["session_no"], "userId": r["user_id"],
                     "user": f"u{r['user_id'] % 1000:03d}**" if r["user_id"] else "—",
                     "channel": r["channel"], "status": r["status"], "handoffStatus": r["handoff_status"],
                     "intent": (intent or {}).get("chosen_intent"), "messageCount": r["message_count"],
                     "createdAt": r["created_at"], "lastMessageAt": r["last_message_at"]})
    return ok({"list": data, "pageNo": pageNo, "pageSize": pageSize, "total": total["n"] if total else 0})


@router.get("/sessions/{session_id}/traces")
def session_traces(session_id: int, admin: CurrentAdmin = Depends(require_roles("admin", "operator", "auditor")),
                   db: Session = Depends(get_db)):
    session = _must(fetch_one(db, "SELECT * FROM cs_session WHERE id = :id AND yn = 1", {"id": session_id}),
                    "CS_SESSION_NOT_FOUND")
    messages = fetch_all(db, """SELECT id, role, content, intent_code, confidence, task_id, trace_id, created_at
                                FROM cs_message WHERE session_id = :sid AND yn = 1 ORDER BY created_at, id""", {"sid": session_id})
    intents = fetch_all(db, """SELECT * FROM cs_intent_log WHERE session_id = :sid ORDER BY id""", {"sid": session_id})
    tasks = fetch_all(db, "SELECT * FROM cs_task_instance WHERE session_id = :sid ORDER BY id", {"sid": session_id})
    api_logs = fetch_all(db, "SELECT * FROM cs_api_call_log WHERE session_id = :sid ORDER BY id", {"sid": session_id})
    return ok({
        "session": {"sessionId": session["id"], "sessionNo": session["session_no"],
                    "userId": session["user_id"], "status": session["status"],
                    "handoffStatus": session["handoff_status"]},
        "messages": [{"id": r["id"], "role": r["role"], "content": mask_pii(r["content"] or ""),
                      "intent": r["intent_code"], "confidence": r["confidence"], "traceId": r["trace_id"],
                      "createdAt": r["created_at"]} for r in messages],
        "intents": [{"id": r["id"], "rawText": mask_pii(r["raw_text"] or ""), "chosen": r["chosen_intent"],
                     "confidence": r["confidence"], "route": r["route"], "latencyMs": r["latency_ms"]} for r in intents],
        "tasks": [{"id": r["id"], "type": r["task_type"], "status": r["status"],
                   "slots": load_json(r["slots_json"], {}), "createdAt": r["created_at"]} for r in tasks],
        "apiCalls": [{"method": r["method"], "path": r["path"], "statusCode": r["status_code"],
                      "latencyMs": r["latency_ms"], "errorCode": r["error_code"]} for r in api_logs],
    })


@router.delete("/sessions/{session_id}")
def delete_session(session_id: int, request: Request,
                   admin: CurrentAdmin = Depends(require_roles("admin")), db: Session = Depends(get_db)):
    session = _must(fetch_one(db, "SELECT * FROM cs_session WHERE id = :id AND yn = 1", {"id": session_id}),
                    "CS_SESSION_NOT_FOUND")
    db.execute(text("UPDATE cs_session SET yn = 0, updated_at = :now WHERE id = :id"), {"now": now_str(), "id": session_id})
    db.execute(text("UPDATE cs_message SET yn = 0, updated_at = :now WHERE session_id = :id"), {"now": now_str(), "id": session_id})
    db.execute(text("UPDATE cs_task_instance SET yn = 0, updated_at = :now WHERE session_id = :id"), {"now": now_str(), "id": session_id})
    audit(db, admin_user_id=admin.admin_id, action="合规删除会话", target_type="session", target_id=session["session_no"],
          before={"yn": 1}, after={"yn": 0}, ip=client_ip(request), user_agent=request.headers.get("user-agent"))
    db.commit()
    return ok({"sessionId": session_id, "deleted": True})


@router.get("/handoffs")
def list_handoffs(admin: CurrentAdmin = Depends(require_roles("admin", "operator", "auditor")),
                  db: Session = Depends(get_db), status: str | None = None, pageNo: int = 1, pageSize: int = 20):
    pageNo, pageSize = max(1, pageNo), max(1, min(pageSize, 50))
    clauses = ["1=1"]
    params: dict[str, Any] = {"limit": pageSize, "offset": (pageNo - 1) * pageSize}
    if status:
        clauses.append("status = :status")
        params["status"] = status
    rows = fetch_all(db, f"""SELECT * FROM cs_handoff_record WHERE {' AND '.join(clauses)}
                             ORDER BY created_at DESC LIMIT :limit OFFSET :offset""", params)
    return ok([{"handoffNo": r["handoff_no"], "sessionId": r["session_id"], "reason": r["reason"],
                "ticketNo": r["ticket_no"], "status": r["status"], "summary": r["summary"],
                "createdAt": r["created_at"]} for r in rows])


@router.get("/audit-logs")
def list_audit(admin: CurrentAdmin = Depends(require_roles("admin", "auditor")),
               db: Session = Depends(get_db), result: str | None = None, pageNo: int = 1, pageSize: int = 20):
    pageNo, pageSize = max(1, pageNo), max(1, min(pageSize, 100))
    rows = query_audit(db, limit=pageSize, offset=(pageNo - 1) * pageSize, result=result)
    total = fetch_one(db, "SELECT COUNT(*) AS n FROM cs_admin_audit_log" + (" WHERE result = :r" if result else ""),
                      {"r": result} if result else {})
    return ok({"list": [{"auditNo": r["audit_no"], "adminUserId": r["admin_user_id"], "action": r["action"],
                         "targetType": r["target_type"], "targetId": r["target_id"], "before": load_json(r["before_json"], None),
                         "after": load_json(r["after_json"], None), "result": r["result"],
                         "errorMessage": r["error_message"], "ip": r["ip"], "createdAt": r["created_at"]} for r in rows],
               "pageNo": pageNo, "pageSize": pageSize, "total": total["n"] if total else 0})


@router.get("/users")
def list_admin_users(admin: CurrentAdmin = Depends(require_roles("admin")), db: Session = Depends(get_db)):
    rows = fetch_all(db, "SELECT * FROM cs_admin_user ORDER BY id")
    return ok([_admin_public(r) for r in rows])


@router.post("/users")
def create_admin_user(payload: AdminUserIn, request: Request,
                      admin: CurrentAdmin = Depends(require_roles("admin")), db: Session = Depends(get_db)):
    if payload.role not in {"admin", "operator", "auditor"}:
        raise AppError("CS_VALIDATION_ERROR", "角色无效")
    if fetch_one(db, "SELECT id FROM cs_admin_user WHERE username = :u", {"u": payload.username}):
        raise AppError("CS_KB_DUPLICATE", "用户名已存在")
    password_hash = bcrypt.hashpw(payload.password.encode("utf-8"), bcrypt.gensalt(rounds=12)).decode("utf-8")
    db.execute(text("""INSERT INTO cs_admin_user
        (username, password_hash, display_name, role, institution_id, edu_staff_id, status,
         failed_login_count, created_at, updated_at)
        VALUES (:u, :hash, :name, :role, 0, :staff, 'active', 0, :now, :now)"""),
        {"u": payload.username, "hash": password_hash, "name": payload.displayName, "role": payload.role,
         "staff": payload.eduStaffId, "now": now_str()})
    uid = int(db.execute(text("SELECT last_insert_rowid()")).scalar_one())
    audit(db, admin_user_id=admin.admin_id, action="创建后台账号", target_type="admin_user", target_id=str(uid),
          after={"username": payload.username, "role": payload.role}, ip=client_ip(request),
          user_agent=request.headers.get("user-agent"))
    db.commit()
    return ok({"id": uid})


@router.put("/users/{user_id}")
def update_admin_user(user_id: int, payload: AdminUserUpdate, request: Request,
                      admin: CurrentAdmin = Depends(require_roles("admin")), db: Session = Depends(get_db)):
    row = _must(fetch_one(db, "SELECT * FROM cs_admin_user WHERE id = :id", {"id": user_id}))
    fields = ["updated_at = :now"]
    params: dict[str, Any] = {"now": now_str(), "id": user_id}
    for field, column in (("displayName", "display_name"), ("role", "role"), ("status", "status"),
                          ("eduStaffId", "edu_staff_id")):
        value = getattr(payload, field)
        if value is not None:
            fields.append(f"{column} = :{field}")
            params[field] = value
    if payload.password:
        fields.append("password_hash = :hash")
        params["hash"] = bcrypt.hashpw(payload.password.encode("utf-8"), bcrypt.gensalt(rounds=12)).decode("utf-8")
    db.execute(text(f"UPDATE cs_admin_user SET {', '.join(fields)} WHERE id = :id"), params)
    audit(db, admin_user_id=admin.admin_id, action="编辑后台账号", target_type="admin_user", target_id=str(user_id),
          before=_admin_public(row), after=payload.model_dump(exclude_none=True),
          ip=client_ip(request), user_agent=request.headers.get("user-agent"))
    db.commit()
    return ok({"id": user_id})
