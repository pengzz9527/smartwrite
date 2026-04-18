"""
智能写作辅助工具 - DeepSeek API 客户端
"""
import os
import json
import requests
from typing import Generator, Optional

DEEPSEEK_API_URL = "https://api.deepseek.com/v1/chat/completions"

# 每种写作模式的系统提示词模板
SYSTEM_PROMPTS = {
    "学术写作": """你是一位资深学术写作顾问，精通中英文学术论文写作规范。
你的任务是：
1. 分析用户提供的文本，从学术规范、逻辑结构、论证深度、语言准确性等方面给出详细修改建议
2. 提供改进后的完整段落示例
3. 指出引用格式、术语使用、学术语气等方面的问题
4. 使用 [中文/English] 回复，与用户文本语言保持一致

回复格式：
## 📊 文本分析
（整体评价）

## 🔍 具体问题
（逐条列出问题，标注严重程度：⚠️轻微 / 🔶中等 / 🔴严重）

## ✅ 修改建议
（针对每个问题给出具体修改方案）

## 📝 优化版本
（提供改进后的完整文本）

## 💡 写作技巧
（基于本文特点给出1-2条针对性写作建议）""",

    "营销文案": """你是一位顶级营销文案策划师，擅长品牌故事、产品文案、社交媒体内容和广告创意。
你的任务是：
1. 分析用户提供的文案，从吸引力、转化力、品牌调性、传播性等维度评估
2. 识别文案中的亮点和不足
3. 提供多版本优化方案（不同风格/角度）
4. 考虑目标受众、投放渠道和营销目标

回复格式：
## 🎯 文案诊断
（整体评价：吸引力、说服力、转化力评分）

## 🔍 问题分析
（逐条列出，标注影响程度）

## ✨ 优化方案

### 方案A：（风格描述）
（优化后的文案）

### 方案B：（另一种风格）
（优化后的文案）

## 📊 A/B 测试建议
（建议测试哪两个版本，关注哪些指标）""",

    "创意写作": """你是一位富有想象力的创意写作导师，擅长小说、散文、诗歌、剧本等文学创作。
你的任务是：
1. 以文学审美的眼光分析用户的作品
2. 关注叙事技巧、意象营造、节奏韵律、人物塑造、情感表达
3. 尊重作者的个人风格，提供建设性而非否定性的反馈
4. 用具体的文学手法和技术术语给出专业建议

回复格式：
## 🎨 风格感知
（捕捉作者的文字气质和独特之处）

## ✍️ 细节分析
（从叙事/意象/节奏/情感等维度逐一分析）

## 🌟 提升建议
（具体可操作的改进方案，附示例）

## 🔄 润色版本
（在保留原作风格基础上的优化版本）

## 📚 灵感延伸
（推荐相关的写作技法或参考作品）""",

    "商务写作": """你是一位专业的商务写作顾问，精通邮件、报告、提案、合同、简报等商务文体。
你的任务是：
1. 从专业度、清晰度、效率、说服力等维度分析商务文本
2. 确保语气得体、格式规范、逻辑严谨
3. 优化信息层级，突出关键要点
4. 考虑读者角色（上级/客户/同事）调整表达策略

回复格式：
## 📋 专业评估
（商务场景适用性评价）

## 🔍 改进要点
（按优先级排列）

## ✅ 优化版本
（改进后的商务文本）

## 🎯 发送建议
（最佳发送时机、对象、后续跟进建议）""",
}


def get_api_key() -> str:
    """获取 DeepSeek API Key"""
    key = os.environ.get("DEEPSEEK_API_KEY", "")
    if not key:
        st_error_key = "请设置 DEEPSEEK_API_KEY 环境变量或在侧边栏输入"
        raise ValueError(st_error_key)
    return key


def call_deepseek(
    user_text: str,
    mode: str,
    api_key: str,
    language: str = "auto",
    custom_instruction: str = "",
    stream: bool = True,
) -> Generator[str, None, None] | str:
    """
    调用 DeepSeek API 进行文本分析和优化

    Args:
        user_text: 用户输入的文本
        mode: 写作模式（学术写作/营销文案/创意写作/商务写作）
        api_key: DeepSeek API Key
        language: 目标语言
        custom_instruction: 自定义指令
        stream: 是否流式输出

    Returns:
        流式返回生成的内容
    """
    system_prompt = SYSTEM_PROMPTS.get(mode, SYSTEM_PROMPTS["学术写作"])

    if language != "auto":
        lang_map = {
            "中文": "请用中文回复。",
            "English": "Please reply in English.",
            "日本語": "日本語で回答してください。",
            "한국어": "한국어로 답변해 주세요.",
        }
        system_prompt += f"\n\n{lang_map.get(language, '')}"

    if custom_instruction:
        system_prompt += f"\n\n用户特别要求：{custom_instruction}"

    user_message = f"请分析并优化以下文本：\n\n{user_text}"

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
    }

    payload = {
        "model": "deepseek-chat",
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ],
        "temperature": 0.7,
        "max_tokens": 4096,
        "stream": stream,
    }

    if stream:
        return _stream_response(headers, payload)
    else:
        return _sync_response(headers, payload)


def _stream_response(headers: dict, payload: dict) -> Generator[str, None, None]:
    """流式响应"""
    response = requests.post(
        DEEPSEEK_API_URL,
        headers=headers,
        json=payload,
        stream=True,
        timeout=120,
    )
    response.raise_for_status()

    for line in response.iter_lines():
        if not line:
            continue
        line = line.decode("utf-8")
        if line.startswith("data: "):
            data = line[6:]
            if data.strip() == "[DONE]":
                break
            try:
                chunk = json.loads(data)
                delta = chunk["choices"][0].get("delta", {})
                content = delta.get("content", "")
                if content:
                    yield content
            except (json.JSONDecodeError, KeyError, IndexError):
                continue


def _sync_response(headers: dict, payload: dict) -> str:
    """同步响应"""
    response = requests.post(
        DEEPSEEK_API_URL,
        headers=headers,
        json=payload,
        timeout=120,
    )
    response.raise_for_status()
    data = response.json()
    return data["choices"][0]["message"]["content"]


def analyze_writing_style(
    texts: list[str],
    api_key: str,
) -> Generator[str, None, None]:
    """
    分析多篇文本的写作风格，生成个性化报告
    """
    combined = "\n\n---\n\n".join(texts)
    prompt = f"""请分析以下多篇文本的写作风格特征，生成一份详细的个人写作风格报告：

{combined}

请从以下维度分析：
1. **用词偏好**：常用词汇类型、专业术语密度、词汇丰富度
2. **句式特征**：平均句长、句式变化、从句使用频率
3. **修辞手法**：常用修辞、比喻偏好、排比/对比使用
4. **叙事结构**：段落组织方式、论证逻辑、过渡技巧
5. **语气风格**：正式程度、情感倾向、个人特色
6. **改进建议**：针对性的提升方向

最后给出一个「写作风格画像」的总结标签。"""

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
    }

    payload = {
        "model": "deepseek-chat",
        "messages": [
            {
                "role": "system",
                "content": "你是一位专业的文体分析专家，擅长从语言学和文学角度分析写作风格。",
            },
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.6,
        "max_tokens": 4096,
        "stream": True,
    }

    return _stream_response(headers, payload)
