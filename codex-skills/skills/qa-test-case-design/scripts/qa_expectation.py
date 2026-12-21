"""Shared QA wording checks for cards and JSON handoffs."""
import re

def vague(text):
    value = re.sub(r"[\s。.!！?？、，,：:*_`]+", "", text).casefold()
    return not value or any(word in value for word in (
        "符合预期", "系统正常", "正常显示", "workscorrectly", "待确认", "待补充",
    )) or value in {"正常", "通过", "成功", "无异常", "按需准备", "ok", "pass", "tbd", "todo", "-", "正常运行"}
