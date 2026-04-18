"""
技术书籍写作模块 - 大纲生成、章节撰写、案例编写
"""
import json
import requests
from typing import Generator, Optional
from utils.deepseek_client import DEEPSEEK_API_URL, _stream_response, _sync_response


def generate_book_outline(
    title: str,
    topic: str,
    target_audience: str,
    chapter_count: int,
    api_key: str,
    language: str = "中文",
    extra_requirements: str = "",
) -> Generator[str, None, None]:
    """
    生成技术书籍大纲

    Args:
        title: 书名
        topic: 技术主题（如 DuckDB）
        target_audience: 目标读者
        chapter_count: 章节数量
        api_key: API Key
        language: 语言
        extra_requirements: 额外要求
    """
    prompt = f"""请为以下技术书籍生成详细大纲：

**书名**：{title}
**技术主题**：{topic}
**目标读者**：{target_audience}
**章节数量**：约 {chapter_count} 章

要求：
1. 每章需包含：章标题、章简介（2-3句）、3-5个小节标题
2. 如果是案例类书籍（如"XX应用100例"），每章需列出案例名称和简要描述
3. 大纲遵循由浅入深、从基础到进阶的学习路径
4. 每章标注预计字数
5. 在开头给出全书总字数估算和预计阅读时间

输出格式：

# 📖 《{title}》完整大纲

## 📋 书籍概要
- **目标读者**：...
- **预计总字数**：约 XX 万字
- **预计章节数**：XX 章
- **阅读时长**：约 XX 小时

## 📑 章节大纲

### 第1章：XXXX（预计 X 千字）
> 章简介...

1.1 小节标题
1.2 小节标题
1.3 小节标题

### 第2章：XXXX（预计 X 千字）
...（以此类推）

{extra_requirements}"""

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
    }

    payload = {
        "model": "deepseek-chat",
        "messages": [
            {
                "role": "system",
                "content": """你是一位资深技术书籍策划编辑，拥有丰富的计算机类图书出版经验。
你擅长：
1. 设计清晰的学习路径和章节结构
2. 平衡理论深度与实践案例
3. 把握目标读者的知识水平和学习节奏
4. 规划案例类书籍的案例梯度和覆盖面

请生成专业、实用、结构清晰的书籍大纲。""",
            },
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.7,
        "max_tokens": 4096,
        "stream": True,
    }

    return _stream_response(headers, payload)


def generate_chapter(
    title: str,
    topic: str,
    chapter_title: str,
    chapter_number: int,
    section_titles: list[str],
    outline_context: str,
    api_key: str,
    code_style: str = "完整可运行",
    language: str = "中文",
    extra_requirements: str = "",
) -> Generator[str, None, None]:
    """
    生成单个章节的完整内容
    """
    sections_text = "\n".join(f"  - {s}" for s in section_titles) if section_titles else "  （由 AI 自行规划小节）"

    prompt = f"""请撰写以下技术书籍章节的完整内容：

**书名**：{title}
**技术主题**：{topic}
**第{chapter_number}章**：{chapter_title}
**包含小节**：
{sections_text}

**代码风格要求**：{code_style}

**全书上下文（大纲）**：
{outline_context[:2000]}

撰写要求：
1. 每个小节需有充分的技术解释
2. 代码示例必须完整可运行，包含必要的 import 和注释
3. 关键概念用通俗语言解释，避免"显然""易知"等跳跃
4. 每章末尾添加「本章小结」和「练习题」
5. 如涉及数据库操作，提供完整的建表、插入、查询示例
6. 章节开头添加「本章导读」说明学习目标

输出格式：

# 第{chapter_number}章 {chapter_title}

## 本章导读
（学习目标、前置知识、章节概要）

## {chapter_number}.1 小节标题

正文内容...

```sql
-- 代码示例
SELECT ...
```

### 关键点总结
（本节核心要点）

（后续小节以此类推）

## 📝 本章小结
（3-5 个要点回顾）

## 🏋️ 练习题
（3-5 道实践练习）

{extra_requirements}"""

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
    }

    payload = {
        "model": "deepseek-chat",
        "messages": [
            {
                "role": "system",
                "content": f"""你是一位畅销技术书籍作者，擅长撰写 {topic} 相关的技术教程。
你的写作风格：
1. 语言清晰易懂，循序渐进
2. 代码示例丰富且完整可运行
3. 善用类比和图示说明抽象概念
4. 注重实战，每个知识点都配合实际案例
5. 章节结构规范，适合出版级质量

请撰写高质量的技术书籍章节内容。""",
            },
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.6,
        "max_tokens": 8192,
        "stream": True,
    }

    return _stream_response(headers, payload)


def generate_case(
    topic: str,
    case_number: int,
    case_title: str,
    case_category: str,
    difficulty: str,
    api_key: str,
    context: str = "",
) -> Generator[str, None, None]:
    """
    生成单个案例的完整内容
    """
    difficulty_guide = {
        "入门": "使用基础 SQL 和简单场景，适合初学者快速上手",
        "进阶": "涉及多表关联、窗口函数、子查询等中级技巧",
        "高级": "使用高级特性如 UDF、扩展、性能优化、架构设计等",
    }

    prompt = f"""请为技术案例书籍撰写以下案例的完整内容：

**技术主题**：{topic}
**案例编号**：第 {case_number} 例
**案例名称**：{case_title}
**案例分类**：{case_category}
**难度级别**：{difficulty} — {difficulty_guide.get(difficulty, '')}

**上下文信息**：
{context[:1000] if context else "无"}

撰写要求：
1. 案例结构完整：场景描述 → 数据准备 → 解决方案 → 代码实现 → 结果分析
2. SQL 代码必须完整可运行
3. 包含真实业务场景的数据建模
4. 关键步骤添加详细注释
5. 输出结果用表格展示
6. 添加「举一反三」延伸思考

输出格式：

## 第 {case_number} 例：{case_title}

### 🎯 场景描述
（真实业务场景，为什么需要这个方案）

### 📊 数据准备
```sql
-- 建表语句
CREATE TABLE ...

-- 示例数据
INSERT INTO ...
```

### 💡 解决方案
（技术思路和关键决策点）

### 🖥️ 代码实现
```sql
-- 完整查询/解决方案
...
```

### 📋 结果展示
（用表格展示查询结果）

### 🔍 关键知识点
（本例涉及的核心技术点解释）

### 🔄 举一反三
（1-2 个变体场景或延伸练习）
"""

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
    }

    payload = {
        "model": "deepseek-chat",
        "messages": [
            {
                "role": "system",
                "content": f"""你是一位资深 {topic} 技术专家和畅销技术书作者。
你擅长编写真实业务场景的技术案例，每个案例都像一个迷你项目：
- 场景真实，数据有意义
- 代码完整，读者可以跟着做
- 解释到位，不跳步不玄学
- 有延伸思考，举一反三""",
            },
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.6,
        "max_tokens": 8192,
        "stream": True,
    }

    return _stream_response(headers, payload)


def batch_generate_cases(
    topic: str,
    case_plan: list[dict],
    api_key: str,
) -> Generator[str, None, None]:
    """
    批量生成案例目录

    Args:
        case_plan: [{"number": 1, "title": "...", "category": "...", "difficulty": "..."}, ...]
    """
    cases_text = "\n".join(
        f"  {c['number']}. [{c['difficulty']}] {c['title']}（{c['category']}）"
        for c in case_plan
    )

    prompt = f"""请为《{topic}》技术案例书籍生成完整的案例目录规划：

要求规划 {len(case_plan)} 个案例，覆盖以下方向：
{cases_text}

请为上述案例补充更完整的目录信息，包括：
1. 每个案例的完整标题（含编号）
2. 一句话描述（10-20字）
3. 所属分类
4. 难度（入门/进阶/高级）
5. 预计字数
6. 前置案例（依赖哪些前置案例）

按分类分组输出，每个分类一个表格。
"""

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
    }

    payload = {
        "model": "deepseek-chat",
        "messages": [
            {
                "role": "system",
                "content": f"你是一位技术书籍目录策划专家，擅长设计 {topic} 的案例学习路径。",
            },
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.7,
        "max_tokens": 4096,
        "stream": True,
    }

    return _stream_response(headers, payload)


def refine_chapter(
    chapter_content: str,
    feedback: str,
    api_key: str,
) -> Generator[str, None, None]:
    """
    根据反馈修改章节内容
    """
    prompt = f"""请根据以下反馈修改技术书籍章节内容：

**原始内容**：
{chapter_content[:6000]}

**修改要求**：
{feedback}

请输出修改后的完整章节内容。修改处请用 [修改] 标记。
"""

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
    }

    payload = {
        "model": "deepseek-chat",
        "messages": [
            {
                "role": "system",
                "content": "你是一位技术书籍编辑，擅长根据反馈精确修改内容，保持风格一致。",
            },
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.5,
        "max_tokens": 8192,
        "stream": True,
    }

    return _stream_response(headers, payload)
