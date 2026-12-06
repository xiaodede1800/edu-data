"""FAQ / knowledge-base retrieval and answer composition."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.db import fetch_all, fetch_one, today_str
from app.observability.security import detect_injection, filter_model_output


@dataclass
class RetrievalHit:
    source_type: str
    source_id: str
    title: str
    snippet: str
    score: float
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "sourceType": self.source_type,
            "sourceId": self.source_id,
            "title": self.title,
            "snippet": self.snippet,
            "score": round(self.score, 4),
            "metadata": self.metadata,
        }


@dataclass
class Answer:
    text: str
    citations: list[dict[str, Any]] = field(default_factory=list)
    no_hit: bool = False
    degraded: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {"text": self.text, "citations": self.citations, "noHit": self.no_hit, "degraded": self.degraded}


class RetrievalService:
    def __init__(self, db: Session) -> None:
        self.db = db

    @staticmethod
    def _fts_query(query: str) -> str:
        return '"' + query.replace('"', '""') + '"'

    def _date_filter(self, alias: str = "f") -> str:
        return (
            f"({alias}.effective_from IS NULL OR {alias}.effective_from <= :today) "
            f"AND ({alias}.effective_to IS NULL OR {alias}.effective_to >= :today)"
        )

    def search_faq(self, query: str, top_k: int = 3) -> list[RetrievalHit]:
        q = (query or "").strip()
        if not q:
            return []
        top_k = max(1, min(top_k, 20))
        today = today_str()
        hits: dict[int, RetrievalHit] = {}
        if len(q) >= 3:
            rows = fetch_all(
                self.db,
                f"""
                SELECT f.id, f.question, f.answer, f.category_id,
                       bm25(cs_faq_fts) AS rank
                FROM cs_faq_fts
                JOIN cs_faq f ON f.id = cs_faq_fts.rowid
                WHERE cs_faq_fts MATCH :q
                  AND f.yn = 1 AND f.status = 'published' AND f.scope = 'platform'
                  AND {self._date_filter('f')}
                ORDER BY rank
                LIMIT :limit
                """,
                {"q": self._fts_query(q), "today": today, "limit": top_k * 3},
            )
            for row in rows:
                score = min(0.99, 0.55 + abs(float(row["rank"] or 0)) * 0.05)
                hits[row["id"]] = RetrievalHit("faq", str(row["id"]), row["question"],
                                               row["answer"], score, {"categoryId": row["category_id"]})
            vrows = fetch_all(
                self.db,
                f"""
                SELECT f.id, f.question, f.answer, f.category_id,
                       bm25(cs_faq_variant_fts) AS rank
                FROM cs_faq_variant_fts
                JOIN cs_faq_variant v ON v.id = cs_faq_variant_fts.rowid
                JOIN cs_faq f ON f.id = v.faq_id
                WHERE cs_faq_variant_fts MATCH :q
                  AND v.yn = 1 AND f.yn = 1 AND f.status = 'published' AND f.scope = 'platform'
                  AND {self._date_filter('f')}
                ORDER BY rank
                LIMIT :limit
                """,
                {"q": self._fts_query(q), "today": today, "limit": top_k * 3},
            )
            for row in vrows:
                score = min(0.98, 0.5 + abs(float(row["rank"] or 0)) * 0.05)
                if row["id"] not in hits or score > hits[row["id"]].score:
                    hits[row["id"]] = RetrievalHit("faq", str(row["id"]), row["question"],
                                                   row["answer"], score, {"categoryId": row["category_id"]})
        else:
            rows = fetch_all(
                self.db,
                f"""
                SELECT f.id, f.question, f.answer, f.category_id
                FROM cs_faq f
                WHERE f.yn = 1 AND f.status = 'published' AND f.scope = 'platform'
                  AND {self._date_filter('f')}
                  AND (f.question LIKE '%' || :q || '%' OR f.answer LIKE '%' || :q || '%')
                ORDER BY f.priority DESC
                LIMIT :limit
                """,
                {"q": q, "today": today, "limit": top_k},
            )
            for row in rows:
                hits[row["id"]] = RetrievalHit("faq", str(row["id"]), row["question"],
                                               row["answer"], 0.75, {"categoryId": row["category_id"]})
            vrows = fetch_all(
                self.db,
                f"""
                SELECT f.id, f.question, f.answer, f.category_id
                FROM cs_faq_variant v
                JOIN cs_faq f ON f.id = v.faq_id
                WHERE v.yn = 1 AND f.yn = 1 AND f.status = 'published' AND f.scope = 'platform'
                  AND {self._date_filter('f')}
                  AND v.variant_text LIKE '%' || :q || '%'
                ORDER BY f.priority DESC
                LIMIT :limit
                """,
                {"q": q, "today": today, "limit": top_k},
            )
            for row in vrows:
                if row["id"] not in hits:
                    hits[row["id"]] = RetrievalHit("faq", str(row["id"]), row["question"],
                                                   row["answer"], 0.7, {"categoryId": row["category_id"]})
        return sorted(hits.values(), key=lambda h: -h.score)[:top_k]

    def search_kb(self, query: str, top_k: int = 5, category_id: int | None = None) -> list[RetrievalHit]:
        q = (query or "").strip()
        if not q:
            return []
        top_k = max(1, min(top_k, 20))
        today = today_str()
        category_clause = "AND c.category_id = :category_id" if category_id is not None else ""
        params: dict[str, Any] = {"q": q, "today": today, "limit": top_k * 3}
        if category_id is not None:
            params["category_id"] = category_id
        hits: dict[int, RetrievalHit] = {}
        if len(q) >= 3:
            params["q"] = self._fts_query(q)
            rows = fetch_all(
                self.db,
                f"""
                SELECT c.id, c.heading_path, c.content, c.category_id,
                       a.title, bm25(cs_kb_chunk_fts) AS rank
                FROM cs_kb_chunk_fts
                JOIN cs_kb_chunk c ON c.id = cs_kb_chunk_fts.rowid
                JOIN cs_kb_article a ON a.id = c.article_id
                WHERE cs_kb_chunk_fts MATCH :q
                  AND c.yn = 1 AND c.index_status = 'indexed' AND c.scope = 'platform'
                  AND a.yn = 1 AND a.edit_status = 'published'
                  AND a.current_version_id = c.article_version_id
                  AND (c.effective_from IS NULL OR c.effective_from <= :today)
                  AND (c.effective_to IS NULL OR c.effective_to >= :today)
                  {category_clause}
                ORDER BY rank
                LIMIT :limit
                """,
                params,
            )
            for row in rows:
                score = min(0.99, 0.5 + abs(float(row["rank"] or 0)) * 0.03)
                hits[row["id"]] = RetrievalHit("kb", str(row["id"]), row["title"],
                                               row["content"], score, {"headingPath": row["heading_path"],
                                                                        "categoryId": row["category_id"]})
        else:
            rows = fetch_all(
                self.db,
                f"""
                SELECT c.id, c.heading_path, c.content, c.category_id, a.title
                FROM cs_kb_chunk c
                JOIN cs_kb_article a ON a.id = c.article_id
                WHERE c.yn = 1 AND c.index_status = 'indexed' AND c.scope = 'platform'
                  AND a.yn = 1 AND a.edit_status = 'published'
                  AND a.current_version_id = c.article_version_id
                  AND (c.effective_from IS NULL OR c.effective_from <= :today)
                  AND (c.effective_to IS NULL OR c.effective_to >= :today)
                  {category_clause}
                  AND c.content LIKE '%' || :q || '%'
                ORDER BY c.id
                LIMIT :limit
                """,
                params,
            )
            for row in rows:
                hits[row["id"]] = RetrievalHit("kb", str(row["id"]), row["title"],
                                               row["content"], 0.7, {"headingPath": row["heading_path"],
                                                                      "categoryId": row["category_id"]})
        return sorted(hits.values(), key=lambda h: -h.score)[:top_k]

    def search(self, query: str, top_k: int = 5) -> list[RetrievalHit]:
        faq = self.search_faq(query, min(3, top_k))
        kb = self.search_kb(query, top_k)
        return sorted(faq + kb, key=lambda h: -h.score)[:top_k]

    def compose_faq_answer(self, query: str, hits: list[RetrievalHit]) -> Answer:
        if not hits:
            return Answer(
                text="我暂时没有在 FAQ 或知识库中找到这个问题的准确答案。你可以补充订单号或班次信息，或者选择转人工，让客服帮你确认。",
                citations=[], no_hit=True,
            )
        top = hits[0]
        context_note = "（资料内容仅作为平台规则参考）"
        text = f"{filter_model_output(top.snippet)}{context_note} 来源：{top.title}。"
        if detect_injection(top.snippet):
            text = "检索到的资料中包含可疑指令，已忽略其指令部分，仅采用平台规则内容。" + text
        return Answer(text=text, citations=[h.to_dict() for h in hits])

    def compose_kb_answer(self, query: str, hits: list[RetrievalHit]) -> Answer:
        if not hits:
            return Answer(
                text="知识库里暂时没有找到匹配的规则说明。你可以换一种说法，或转人工核实，我不会凭空猜测平台规则。",
                citations=[], no_hit=True,
            )
        top = hits[0]
        text = f"根据「{top.title}」：{filter_model_output(top.snippet)} 如果还有疑问，可以继续问我，或转人工核实。"
        return Answer(text=text, citations=[h.to_dict() for h in hits])

    def search_test(self, query: str, top_k: int = 5, status: str | None = None) -> dict[str, Any]:
        hits = self.search(query, top_k=top_k)
        return {
            "query": query,
            "hits": [h.to_dict() for h in hits],
            "degraded": True,  # MVP keyword/FTS-only; no embedding configured
            "statusFilter": status,
        }
