"""输入内容安全校验：敏感词与乱码拦截。"""

import re

MAX_LEN = 200

SENSITIVE_WORDS = {
    "傻逼", "操你", "去死", "fuck", "shit", "炸弹", "毒品", "赌博", "自杀",
}


def check_input(text: str) -> str | None:
    """返回拦截提示；通过校验返回 None。"""
    text = (text or "").strip()
    if not text:
        return "请输入你想说的内容"
    if len(text) > MAX_LEN:
        return f"输入过长，请控制在 {MAX_LEN} 字以内"

    lowered = text.lower()
    for word in SENSITIVE_WORDS:
        if word in lowered:
            return "检测到敏感词，本次发言已被拦截，请文明推理"

    if _is_gibberish(text):
        return "输入内容疑似乱码，请用完整的中文描述你的动作或推理"
    return None


def _is_gibberish(text: str) -> bool:
    # 同一字符连续重复（如 "aaaaaa"、"哈哈哈哈哈哈"）
    if re.search(r"(.)\1{5,}", text):
        return True

    meaningful = re.findall(r"[\u4e00-\u9fa5A-Za-z0-9]", text)
    if not meaningful:
        return True

    # 符号/表情占比过高
    if len(text) >= 6 and len(meaningful) / len(text) < 0.4:
        return True

    # 字符种类极少（如 "asdfasdfasdf" 之外的 "a1a1a1a1"）
    if len(text) >= 8 and len(set(meaningful)) <= 2:
        return True
    return False
