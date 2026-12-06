"""Convert a pytest JUnit XML file into a Markdown test report."""
from __future__ import annotations

import argparse
import platform
import sys
import xml.etree.ElementTree as ET
from collections import OrderedDict
from datetime import datetime
from pathlib import Path

import pytest

MODULE_INFO = OrderedDict([
    ("tests.test_health_config", ("健康检查与配置", "配置校验、SQLite 建库/种子、健康探针")),
    ("tests.test_auth", ("认证与权限", "学生会话 token、后台登录锁定、RBAC、越权访问")),
    ("tests.test_session_api", ("会话与消息 API", "建会话、历史、分页、幂等、业务对象、转人工、关闭")),
    ("tests.test_intent_classifier", ("意图识别", "规则分类、实体抽取、追问澄清、任务延续/切换")),
    ("tests.test_conversation", ("对话编排", "订单、课程、学习进度、FAQ/KB、转人工、任务栈")),
    ("tests.test_refund_flow", ("退款任务流", "槽位收集、金额校验、多明细选择、重复拦截、取消")),
    ("tests.test_ticket_flow", ("工单任务流", "投诉/售后工单、订单关联、多课程选择、确认与取消")),
    ("tests.test_taskflow_engine", ("任务引擎", "流程发布校验、挂起/恢复、栈上限、执行中取消")),
    ("tests.test_retrieval", ("检索服务", "FAQ/KB FTS、LIKE 兜底、草稿/下线过滤、引用与注入防护")),
    ("tests.test_edudata_fake", ("edu-data 契约", "用户/订单/退款/工单/进度、幂等与越权约束")),
    ("tests.test_admin_api", ("后台管理 API", "KB/FAQ/流程/模型/指标/会话轨迹/审计/账号")),
    ("tests.test_security_observability", ("安全与可观测性", "脱敏、密钥加解密、工具白名单、trace、审计、限流")),
    ("tests.test_sse_and_observability", ("SSE 与指标", "SSE 事件协议、消息落库、外部调用日志、内存指标")),
])


def _text(node: ET.Element | None) -> str:
    return (node.text or "").strip() if node is not None else ""


def parse(path: Path) -> dict:
    root = ET.parse(path).getroot()
    suite = root.find("testsuite") if root.tag == "testsuites" else root
    cases = []
    for case in suite.iter("testcase"):
        failure = case.find("failure")
        error = case.find("error")
        skipped = case.find("skipped")
        if failure is not None:
            status = "失败"
            detail = _text(failure)
        elif error is not None:
            status = "错误"
            detail = _text(error)
        elif skipped is not None:
            status = "跳过"
            detail = _text(skipped)
        else:
            status = "通过"
            detail = ""
        cases.append({
            "classname": case.get("classname", ""),
            "name": case.get("name", ""),
            "time": float(case.get("time", "0") or 0),
            "status": status,
            "detail": detail,
        })
    return {
        "suite": suite,
        "cases": cases,
        "timestamp": suite.get("timestamp", ""),
        "time": float(suite.get("time", "0") or 0),
        "tests": int(suite.get("tests", len(cases)) or 0),
        "failures": int(suite.get("failures", "0") or 0),
        "errors": int(suite.get("errors", "0") or 0),
        "skipped": int(suite.get("skipped", "0") or 0),
    }


def render(data: dict, source: Path) -> str:
    cases = data["cases"]
    passed = sum(1 for case in cases if case["status"] == "通过")
    failed = sum(1 for case in cases if case["status"] == "失败")
    errors = sum(1 for case in cases if case["status"] == "错误")
    skipped = sum(1 for case in cases if case["status"] == "跳过")
    total = len(cases)
    timestamp = data["timestamp"] or datetime.now().strftime("%Y-%m-%dT%H:%M:%S")
    duration = data["time"]

    grouped: dict[str, list[dict]] = OrderedDict()
    for case in cases:
        key = case["classname"]
        grouped.setdefault(key, []).append(case)

    lines = [
        "# 教育智能客服系统 · 后端单元测试报告",
        "",
        f"- 报告生成时间：{timestamp.replace('T', ' ')}",
        f"- 测试框架：pytest {pytest.__version__} / Python {platform.python_version()}",
        f"- 数据环境：SQLite（每次用例重建 schema + seed）、fake edu-data、mock LLM",
        f"- 执行命令：`python -m pytest`（JUnit XML 由 `--junitxml` 生成）",
        "",
        "## 一、结果概览",
        "",
        "| 指标 | 数量 |",
        "|------|------|",
        f"| 用例总数 | {total} |",
        f"| 通过 | {passed} |",
        f"| 失败 | {failed} |",
        f"| 错误 | {errors} |",
        f"| 跳过 | {skipped} |",
        f"| 总耗时 | {duration:.2f}s |",
        "",
        f"**结论：{'全部用例通过' if failed == 0 and errors == 0 else '存在未通过用例，详见明细'}。**",
        "",
        "## 二、按模块统计",
        "",
        "| 模块 | 用例数 | 通过 | 失败 | 错误 | 跳过 | 耗时 |",
        "|------|--------|------|------|------|------|------|",
    ]
    for classname, items in grouped.items():
        module = classname.split(".")[-1].replace("test_", "")
        info = MODULE_INFO.get(classname)
        title = info[0] if info else module
        p = sum(1 for item in items if item["status"] == "通过")
        f = sum(1 for item in items if item["status"] == "失败")
        e = sum(1 for item in items if item["status"] == "错误")
        s = sum(1 for item in items if item["status"] == "跳过")
        cost = sum(item["time"] for item in items)
        lines.append(f"| {title} | {len(items)} | {p} | {f} | {e} | {s} | {cost:.2f}s |")

    lines += ["", "## 三、覆盖范围", "", "| 模块 | 覆盖内容 |", "|------|----------|"]
    for classname in grouped:
        info = MODULE_INFO.get(classname)
        if info:
            lines.append(f"| {info[0]} | {info[1]} |")

    lines += ["", "## 四、用例明细", ""]
    for classname, items in grouped.items():
        info = MODULE_INFO.get(classname)
        title = info[0] if info else classname
        lines += [f"### {title}（{classname}）", "",
                  "| # | 用例 | 结果 | 耗时 |", "|---|------|------|------|"]
        for index, item in enumerate(items, start=1):
            lines.append(f"| {index} | `{item['name']}` | {item['status']} | {item['time'] * 1000:.0f} ms |")
        failures = [item for item in items if item["status"] in {"失败", "错误"}]
        if failures:
            lines.append("")
            for item in failures:
                lines.append(f"**{item['name']}**：")
                lines.append("```")
                lines.append(item["detail"][:2000])
                lines.append("```")
        lines.append("")

    lines += [
        "## 五、测试环境说明",
        "",
        "- 每个用例启动独立的 FastAPI `TestClient` 生命周期，并在同一 SQLite 文件上重建全部表与种子数据，避免用例间污染。",
        "- 学生侧通过演示白名单用户 `1001/1002/1003` 与访问码 `DEMO-2026` 获取会话 token。",
        "- 后台账号使用种子数据：`jiangwan`（admin）、`suye`（operator）、`guqing`（auditor），密码均为 `demo2026`。",
        "- 业务数据由 `FakeEduData` 提供，覆盖用户、课程、班次、订单、退款、工单、学习进度及幂等约束。",
        "- Windows 下 SQLite 文件句柄在 `engine.dispose()` 后仍可能被占用，测试夹具采用“删表重建”而非删除文件的方式重置数据库。",
        "",
        "## 六、已知限制与未覆盖项",
        "",
        "1. 未连接真实 MySQL 实例；MySQL 兼容性依据设计文档中的迁移映射，未在本轮自动化测试中验证。",
        "2. `EDU_DATA_MODE=http` 的真实 edu-data 联调未纳入本轮测试，HTTP 客户端仅通过代码审查与 fake 契约覆盖。",
        "3. LLM 仅测试 `mock` 模式；Anthropic / OpenAI 兼容适配器、超时与降级路径未做真实网络调用。",
        "4. 未做并发、压测、长连接 SSE 断线重连与多实例限流测试（当前限流为单进程内存实现）。",
        "5. 未覆盖真实短信/邮件、对象存储、监控上报等外部基础设施。",
        "6. pytest 运行存在 1 条 Starlette 关于 `httpx` TestClient 的弃用告警，不影响用例结果。",
        "",
        "## 七、本轮测试发现并修复的问题",
        "",
        "| 问题 | 修复 |",
        "|------|------|",
        "| 退款任务在追问后丢失刚收集的槽位，导致反复追问订单号 | `_advance_*` 统一回写 `task[\"slots\"]`，并补齐单明细订单的 `orderItemId/studentId` |",
        "| 同一订单号命中多笔订单时，选择后仍重新按订单号查询，无法完成 | 选择分支改为按订单 ID 直接查询详情并结束任务 |",
        "| 任务挂起后恢复时丢失 `__awaiting`，且默认追问订单号 | 恢复时保留等待槽位并按槽位话术追问 |",
        "| 业务对象消息（如班次卡片）被意图澄清拦截 | 业务对象覆盖意图时同步清除 `needs_clarification` |",
        "| 活动任务会吞掉“转人工”请求 | 分类器对 `human_handoff` 禁止任务延续 |",
        "| 无订单上下文的转人工提示“工单无法落单”，体验不佳 | 改为记录转人工请求并给出人工联系方式 |",
        "| 订单查询未采纳追问轮次中的新订单号 | 等待 `orderNo` 时用新实体覆盖旧值 |",
        "",
        f"> 原始 JUnit 结果：`{source.name}`（与本报告同目录）。",
        "",
    ]
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("xml", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    data = parse(args.xml)
    report = render(data, args.xml)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(report, encoding="utf-8")
    print(f"wrote {args.output} ({len(data['cases'])} cases)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
