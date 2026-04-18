"""
智能写作辅助工具 - 主应用
基于 DeepSeek API + Streamlit 的多模式写作助手
"""
import streamlit as st
import os
import sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from utils.deepseek_client import call_deepseek, analyze_writing_style, SYSTEM_PROMPTS
from utils.book_writer import (
    generate_book_outline,
    generate_chapter,
    generate_case,
    batch_generate_cases,
    refine_chapter,
)

# ──────────────────────────────────────────────
# 页面配置
# ──────────────────────────────────────────────
st.set_page_config(
    page_title="✍️ 智能写作辅助工具",
    page_icon="✍️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ──────────────────────────────────────────────
# 自定义样式
# ──────────────────────────────────────────────
st.markdown("""
<style>
    /* 主标题 */
    .main-title {
        font-size: 2.2rem;
        font-weight: 700;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        text-align: center;
        margin-bottom: 0.5rem;
    }

    .subtitle {
        text-align: center;
        color: #888;
        font-size: 1rem;
        margin-bottom: 2rem;
    }

    /* 模式卡片 */
    .mode-card {
        background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
        border-radius: 12px;
        padding: 1.2rem;
        margin: 0.5rem 0;
        border-left: 4px solid #667eea;
    }

    .mode-card h4 {
        margin: 0 0 0.3rem 0;
        color: #333;
    }

    .mode-card p {
        margin: 0;
        font-size: 0.85rem;
        color: #666;
    }

    /* 分析结果容器 */
    .result-container {
        background: #f8f9fa;
        border-radius: 12px;
        padding: 1.5rem;
        border: 1px solid #e9ecef;
        margin-top: 1rem;
    }

    /* 统计卡片 */
    .stat-card {
        background: white;
        border-radius: 8px;
        padding: 1rem;
        text-align: center;
        box-shadow: 0 2px 8px rgba(0,0,0,0.08);
    }

    .stat-number {
        font-size: 1.8rem;
        font-weight: 700;
        color: #667eea;
    }

    .stat-label {
        font-size: 0.8rem;
        color: #999;
    }

    /* 侧边栏 */
    .css-1d391kg {
        padding-top: 1rem;
    }

    /* 按钮 */
    .stButton > button {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        border: none;
        border-radius: 8px;
        padding: 0.6rem 2rem;
        font-weight: 600;
        width: 100%;
    }

    .stButton > button:hover {
        opacity: 0.9;
        transform: translateY(-1px);
    }

    /* 标签页 */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
    }

    .stTabs [data-baseweb="tab"] {
        border-radius: 8px;
        padding: 0.5rem 1rem;
    }
</style>
""", unsafe_allow_html=True)


# ──────────────────────────────────────────────
# 初始化 session state
# ──────────────────────────────────────────────
if "history" not in st.session_state:
    st.session_state.history = []
if "api_key" not in st.session_state:
    # 优先读 Streamlit secrets → 环境变量 → 空
    _secret_key = ""
    try:
        _secret_key = st.secrets.get("DEEPSEEK_API_KEY", "")
    except (FileNotFoundError, KeyError, AttributeError):
        pass
    st.session_state.api_key = _secret_key or os.environ.get("DEEPSEEK_API_KEY", "")
if "style_samples" not in st.session_state:
    st.session_state.style_samples = []
if "book_outline" not in st.session_state:
    st.session_state.book_outline = ""
if "book_chapters" not in st.session_state:
    st.session_state.book_chapters = []
if "generated_content" not in st.session_state:
    st.session_state.generated_content = ""


# ──────────────────────────────────────────────
# 侧边栏
# ──────────────────────────────────────────────
with st.sidebar:
    st.markdown("### ⚙️ 设置")

    # API Key 输入
    _has_secret = False
    try:
        _has_secret = bool(st.secrets.get("DEEPSEEK_API_KEY", ""))
    except (FileNotFoundError, KeyError, AttributeError):
        pass

    if _has_secret:
        st.success("✅ API Key 已通过 Secrets 配置")
        st.caption("如需更换，可在下方输入新 Key")
    else:
        st.info("💡 可在 Streamlit Cloud Settings → Secrets 中配置 API Key")

    api_key_input = st.text_input(
        "🔑 DeepSeek API Key",
        type="password",
        value=st.session_state.api_key,
        help="在 platform.deepseek.com 获取 API Key",
    )
    if api_key_input:
        st.session_state.api_key = api_key_input

    st.markdown("---")

    # 写作模式选择
    st.markdown("### 📝 写作模式")

    mode_descriptions = {
        "学术写作": "📚 论文、研究报告、学位论文",
        "营销文案": "📢 品牌文案、广告、社交媒体",
        "创意写作": "🎨 小说、散文、诗歌、剧本",
        "商务写作": "💼 邮件、报告、提案、简报",
    }

    selected_mode = st.radio(
        "选择分析模式",
        list(mode_descriptions.keys()),
        format_func=lambda x: mode_descriptions[x],
        label_visibility="collapsed",
    )

    st.markdown("---")

    # 语言设置
    st.markdown("### 🌐 语言")
    language = st.selectbox(
        "回复语言",
        ["auto", "中文", "English", "日本語", "한국어"],
        format_func=lambda x: {
            "auto": "🤖 自动检测",
            "中文": "🇨🇳 中文",
            "English": "🇺🇸 English",
            "日本語": "🇯🇵 日本語",
            "한국어": "🇰🇷 한국어",
        }[x],
        label_visibility="collapsed",
    )

    st.markdown("---")

    # 自定义指令
    st.markdown("### 🎛️ 自定义指令")
    custom_instruction = st.text_area(
        "添加特别要求（可选）",
        placeholder="例如：重点关注术语一致性，使用 APA 格式，目标读者是高中生...",
        height=80,
        label_visibility="collapsed",
    )

    st.markdown("---")

    # 历史记录
    st.markdown("### 📜 历史记录")
    if st.session_state.history:
        for i, item in enumerate(reversed(st.session_state.history[-5:])):
            with st.expander(f"#{len(st.session_state.history)-i} {item['mode']} - {item['time']}"):
                st.caption(item['text'][:100] + "..." if len(item['text']) > 100 else item['text'])
                if st.button("📋 加载", key=f"load_{i}"):
                    st.session_state.load_text = item['text']
                    st.rerun()

        if st.button("🗑️ 清空历史"):
            st.session_state.history = []
            st.rerun()
    else:
        st.caption("暂无历史记录")


# ──────────────────────────────────────────────
# 主内容区
# ──────────────────────────────────────────────

# 标题
st.markdown('<div class="main-title">✍️ 智能写作辅助工具</div>', unsafe_allow_html=True)
st.markdown('<div class="subtitle">基于 DeepSeek 大语言模型 · 支持学术 / 营销 / 创意 / 商务四模式</div>', unsafe_allow_html=True)

# 模式卡片展示
cols = st.columns(4)
mode_icons = {"学术写作": "📚", "营销文案": "📢", "创意写作": "🎨", "商务写作": "💼"}
mode_colors = {"学术写作": "#4A90D9", "营销文案": "#E74C3C", "创意写作": "#F39C12", "商务写作": "#2ECC71"}
mode_descs = {
    "学术写作": "论文写作\n语法纠正\n引用规范\n逻辑优化",
    "营销文案": "吸引力分析\n转化力评估\n多版本方案\nA/B 测试建议",
    "创意写作": "风格感知\n叙事分析\n意象打磨\n文学技法",
    "商务写作": "专业度评估\n清晰度优化\n格式规范\n读者适配",
}

for i, (mode, desc) in enumerate(mode_descs.items()):
    with cols[i]:
        is_active = mode == selected_mode
        border = f"3px solid {mode_colors[mode]}" if is_active else "1px solid #e0e0e0"
        opacity = "1" if is_active else "0.6"
        st.markdown(f"""
        <div style="background:white; border-radius:12px; padding:1rem; text-align:center;
                    border:{border}; opacity:{opacity}; transition:all 0.3s;">
            <div style="font-size:1.8rem;">{mode_icons[mode]}</div>
            <div style="font-weight:600; margin:0.3rem 0; color:{mode_colors[mode]};">{mode}</div>
            <div style="font-size:0.75rem; color:#888; white-space:pre-line;">{desc}</div>
        </div>
        """, unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# ──────────────────────────────────────────────
# 标签页：文本分析 / 风格分析 / 写作练习
# ──────────────────────────────────────────────
tab1, tab2, tab3, tab4 = st.tabs(["📝 文本分析与优化", "🎨 个人风格分析", "📖 写作素材库", "📚 技术书籍写作"])

# ── Tab 1: 文本分析与优化 ──
with tab1:
    col_input, col_output = st.columns([1, 1])

    with col_input:
        st.markdown("#### ✏️ 输入文本")

        # 预加载文本（从历史记录）
        default_text = st.session_state.get("load_text", "")
        if "load_text" in st.session_state:
            del st.session_state.load_text

        user_text = st.text_area(
            "粘贴你的文本",
            value=default_text,
            height=350,
            placeholder="在此粘贴你需要分析和优化的文本...\n\n支持中英文、日韩等多种语言。\n\n💡 小贴士：文本越完整，分析越精准。建议输入完整的段落或章节。",
            label_visibility="collapsed",
        )

        # 文本统计
        if user_text:
            char_count = len(user_text)
            word_count = len(user_text.split())
            line_count = user_text.count('\n') + 1

            stat_cols = st.columns(3)
            with stat_cols[0]:
                st.markdown(f"""
                <div class="stat-card">
                    <div class="stat-number">{char_count}</div>
                    <div class="stat-label">字符数</div>
                </div>
                """, unsafe_allow_html=True)
            with stat_cols[1]:
                st.markdown(f"""
                <div class="stat-card">
                    <div class="stat-number">{word_count}</div>
                    <div class="stat-label">词数</div>
                </div>
                """, unsafe_allow_html=True)
            with stat_cols[2]:
                st.markdown(f"""
                <div class="stat-card">
                    <div class="stat-number">{line_count}</div>
                    <div class="stat-label">行数</div>
                </div>
                """, unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)

        # 分析按钮
        analyze_col1, analyze_col2 = st.columns([3, 1])
        with analyze_col1:
            analyze_btn = st.button("🚀 开始分析", use_container_width=True, type="primary")
        with analyze_col2:
            clear_btn = st.button("🧹 清空", use_container_width=True)

        if clear_btn:
            st.rerun()

    with col_output:
        st.markdown(f"#### 💡 分析结果 <small style='color:#888'>({selected_mode})</small>",
                     unsafe_allow_html=True)

        if analyze_btn:
            if not user_text.strip():
                st.warning("⚠️ 请输入需要分析的文本")
            elif not st.session_state.api_key:
                st.error("🔑 请在侧边栏输入 DeepSeek API Key")
            else:
                # 保存到历史
                st.session_state.history.append({
                    "mode": selected_mode,
                    "text": user_text[:500],
                    "time": datetime.now().strftime("%H:%M"),
                })

                # 流式输出
                with st.container():
                    response_placeholder = st.empty()
                    full_response = ""

                    try:
                        stream = call_deepseek(
                            user_text=user_text,
                            mode=selected_mode,
                            api_key=st.session_state.api_key,
                            language=language,
                            custom_instruction=custom_instruction,
                            stream=True,
                        )

                        for chunk in stream:
                            full_response += chunk
                            response_placeholder.markdown(full_response + "▌")

                        response_placeholder.markdown(full_response)

                    except Exception as e:
                        st.error(f"❌ API 调用失败：{str(e)}")
                        st.info("💡 请检查 API Key 是否正确，或稍后重试")
        else:
            st.markdown("""
            <div style="text-align:center; padding:3rem 1rem; color:#ccc;">
                <div style="font-size:3rem; margin-bottom:1rem;">📝</div>
                <div style="font-size:1.1rem;">输入文本并点击「开始分析」</div>
                <div style="font-size:0.85rem; margin-top:0.5rem;">AI 将为你提供专业的写作建议和优化方案</div>
            </div>
            """, unsafe_allow_html=True)


# ── Tab 2: 个人风格分析 ──
with tab2:
    st.markdown("#### 🎨 个人写作风格分析")
    st.caption("上传多篇你的代表性作品，AI 将分析你的写作风格特征并生成个性化报告")

    col_a, col_b = st.columns([1, 1])

    with col_a:
        st.markdown("##### 📄 添加文本样本")

        sample_text = st.text_area(
            "粘贴你的作品",
            height=200,
            placeholder="粘贴你的一篇代表作品...",
            label_visibility="collapsed",
            key="style_sample_input",
        )

        col_add, col_clear_s = st.columns(2)
        with col_add:
            if st.button("➕ 添加样本", use_container_width=True):
                if sample_text.strip():
                    st.session_state.style_samples.append(sample_text.strip())
                    st.success(f"✅ 已添加第 {len(st.session_state.style_samples)} 个样本")
                else:
                    st.warning("请先输入文本")

        with col_clear_s:
            if st.button("🗑️ 清空样本", use_container_width=True):
                st.session_state.style_samples = []
                st.rerun()

        # 已添加的样本列表
        if st.session_state.style_samples:
            st.markdown(f"**已添加 {len(st.session_state.style_samples)} 个样本：**")
            for i, sample in enumerate(st.session_state.style_samples):
                preview = sample[:60] + "..." if len(sample) > 60 else sample
                st.markdown(f"  {i+1}. `{preview}` ({len(sample)} 字)")

    with col_b:
        st.markdown("##### 📊 风格分析报告")

        if st.session_state.style_samples:
            if st.button("🔍 开始风格分析", use_container_width=True, type="primary", key="style_analyze"):
                if not st.session_state.api_key:
                    st.error("🔑 请在侧边栏输入 DeepSeek API Key")
                else:
                    with st.spinner("正在分析写作风格..."):
                        try:
                            stream = analyze_writing_style(
                                st.session_state.style_samples,
                                st.session_state.api_key,
                            )
                            response_placeholder = st.empty()
                            full_response = ""
                            for chunk in stream:
                                full_response += chunk
                                response_placeholder.markdown(full_response + "▌")
                            response_placeholder.markdown(full_response)
                        except Exception as e:
                            st.error(f"❌ 分析失败：{str(e)}")
        else:
            st.info("👈 请先添加至少 1 个文本样本")


# ── Tab 3: 写作素材库 ──
with tab3:
    st.markdown("#### 📖 写作素材库")
    st.caption("常见写作技巧和模板速查")

    topic = st.selectbox(
        "选择主题",
        [
            "学术论文结构模板",
            "营销文案 AIDA 公式",
            "小说三幕式结构",
            "商务邮件常用句式",
            "过渡词与连接词库",
            "中英文学术用语对照",
        ],
    )

    templates = {
        "学术论文结构模板": """
### 📚 标准学术论文结构

**1. 摘要 (Abstract)**
- 研究背景 (1-2句)
- 研究目的 (1句)
- 研究方法 (1-2句)
- 主要发现 (2-3句)
- 结论与意义 (1-2句)

**2. 引言 (Introduction)**
- 研究背景与现状
- 研究空白（Research Gap）
- 研究目的与问题
- 论文结构预览

**3. 文献综述 (Literature Review)**
- 主题一：相关理论与发现
- 主题二：方法论演变
- 主题三：争议与不足

**4. 方法论 (Methodology)**
- 研究设计
- 数据收集
- 分析方法
- 伦理考量

**5. 结果 (Results)**
- 描述性统计
- 主要发现
- 图表呈现

**6. 讨论 (Discussion)**
- 发现解读
- 与已有研究对比
- 理论贡献
- 实践意义
- 局限性
- 未来方向

**7. 结论 (Conclusion)**
- 核心发现总结
- 贡献重申
- 行动建议
""",

        "营销文案 AIDA 公式": """
### 📢 AIDA 营销文案公式

**A - Attention（吸引注意）**
- 提问式：「你是否也遇到过...？」
- 数据式：「90%的人都不知道...」
- 反常识：「为什么专家说的可能是错的？」
- 故事式：「三年前，我还在...」

**I - Interest（激发兴趣）**
- 痛点共鸣：描述目标用户的困境
- 场景代入：让用户看到自己
- 好奇心：暗示解决方案的存在

**D - Desire（唤起欲望）**
- 利益展示：产品如何解决问题
- 社会证明：用户评价、数据、案例
- 稀缺性：限时/限量/独家
- 对比法：使用前 vs 使用后

**A - Action（促成行动）**
- 明确指令：「立即点击」「马上领取」
- 降低门槛：「免费试用」「无需信用卡」
- 紧迫感：「仅剩最后 XX 名」
- 保障承诺：「不满意全额退款」
""",

        "小说三幕式结构": """
### 🎭 经典三幕式故事结构

**第一幕：铺垫 (Setup) - 约占 25%**
- 日常世界：展示主角的日常生活
- 性格暗示：通过细节暗示人物特质
- 触发事件：打破平衡的关键事件
- 决定时刻：主角做出不可逆的选择

**第二幕：对抗 (Confrontation) - 约占 50%**
- 新世界：进入陌生的领域/情境
- 试炼升级：困难逐步加大
- 盟友与敌人：关键人物登场
- 中点转折：故事方向的重大变化
- 至暗时刻：最接近失败的瞬间
- 觉醒时刻：主角获得关键领悟

**第三幕：解决 (Resolution) - 约占 25%**
- 最终对决：与主要障碍的正面交锋
- 高潮：故事的最高张力时刻
- 结局：新的平衡建立
- 余韵：留给读者的回味空间
""",

        "商务邮件常用句式": """
### 💼 商务邮件模板

**开场白：**
- 正式：Dear Mr./Ms. [Name],
- 半正式：Dear [First Name],
- 群发：Dear Team / To Whom It May Concern,

**开头句式：**
- 感谢：Thank you for your prompt reply / email regarding...
- 回复：Further to our conversation about...
- 介绍：I am writing to inquire about / inform you that...
- 跟进：I wanted to follow up on our meeting regarding...

**正文句式：**
- 请求：Could you please... / I would appreciate it if...
- 建议：I would suggest / recommend that...
- 通知：Please be advised that... / I am pleased to announce...
- 解释：The reason for this is... / This is due to...

**结尾句式：**
- 期待回复：I look forward to hearing from you.
- 感谢：Thank you for your time and consideration.
- 后续：Please do not hesitate to contact me if you have any questions.
- 催促：I would appreciate your feedback by [date].

**结束语：**
- 正式：Best regards, / Yours sincerely,
- 半正式：Kind regards, / Best wishes,
- 随意：Thanks, / Cheers,
""",

        "过渡词与连接词库": """
### 🔗 过渡词与连接词速查

**递进关系：**
此外 (Furthermore) / 而且 (Moreover) / 不仅...而且 (Not only...but also) / 更重要的是 (More importantly)

**转折关系：**
然而 (However) / 但是 (But) / 尽管如此 (Nevertheless) / 相反 (On the contrary) / 与此同时 (Meanwhile)

**因果关系：**
因此 (Therefore) / 所以 (Thus) / 由于 (Due to) / 导致 (Result in) / 鉴于 (Given that)

**举例关系：**
例如 (For example) / 比如 (Such as) / 以...为例 (Take...as an example) / 具体而言 (Specifically)

**对比关系：**
相比之下 (In contrast) / 与...不同 (Unlike) / 反之 (Conversely) / 类似地 (Similarly)

**总结关系：**
总之 (In conclusion) / 综上所述 (To sum up) / 简而言之 (In short) / 归根结底 (Ultimately)

**强调关系：**
事实上 (In fact) / 尤其是 (Especially) / 值得注意的是 (Notably) / 无疑 (Undoubtedly)
""",

        "中英文学术用语对照": """
### 📖 学术用语中英对照

**引出研究：**
- 本研究旨在... / This study aims to...
- 近年来，...受到广泛关注 / In recent years, ...has attracted considerable attention
- 然而，关于...的研究仍然有限 / However, research on...remains limited

**文献综述：**
- 根据[作者]的研究 / According to [Author]'s study
- 先前研究表明 / Previous studies have shown that...
- 在这一领域存在争议 / There is a debate in this field

**方法描述：**
- 采用定量/定性方法 / using quantitative/qualitative methods
- 样本量为... / The sample size was...
- 数据通过...收集 / Data were collected through...

**结果陈述：**
- 结果表明 / The results indicate that...
- 与预期一致/相反 / Consistent with / Contrary to expectations
- 具有统计学意义 (p < 0.05) / statistically significant

**讨论与结论：**
- 这一发现可能归因于... / This finding may be attributed to...
- 本研究的局限性在于 / The limitation of this study lies in...
- 未来研究可以探索 / Future research could explore...
""",
    }

    st.markdown(templates.get(topic, "选择一个主题查看模板"))


# ── Tab 4: 技术书籍写作 ──
with tab4:
    st.markdown("#### 📚 技术书籍写作")
    st.caption("一站式完成技术书籍：规划大纲 → 撰写章节 → 编写案例 → 迭代优化")

    book_subtab1, book_subtab2, book_subtab3, book_subtab4 = st.tabs([
        "📋 书籍大纲", "✍️ 章节撰写", "🧪 案例编写", "🔄 批量案例"
    ])

    # ── 4.1 书籍大纲 ──
    with book_subtab1:
        col_outline_form, col_outline_result = st.columns([1, 1])

        with col_outline_form:
            st.markdown("##### 📝 书籍信息")

            book_title = st.text_input(
                "📖 书名",
                placeholder="例：DuckDB 企业应用 100 例",
                key="book_title",
            )

            book_topic = st.text_input(
                "🔧 技术主题",
                placeholder="例：DuckDB",
                key="book_topic",
            )

            col_aud, col_chap = st.columns(2)
            with col_aud:
                target_audience = st.selectbox(
                    "👥 目标读者",
                    [
                        "初学者（零基础入门）",
                        "初中级开发者（有 SQL 基础）",
                        "中高级开发者（有数据库经验）",
                        "架构师 / 技术负责人",
                        "数据分析师 / 数据科学家",
                    ],
                    key="book_audience",
                )
            with col_chap:
                chapter_count = st.slider("📑 章节数量", 5, 30, 12, key="book_chap_count")

            book_extra = st.text_area(
                "🎛️ 额外要求（可选）",
                placeholder="例：每个案例需要包含真实业务场景，覆盖金融、电商、物联网等领域...",
                height=80,
                key="book_extra",
            )

            if st.button("🚀 生成大纲", use_container_width=True, type="primary", key="gen_outline"):
                if not book_title.strip():
                    st.warning("⚠️ 请输入书名")
                elif not book_topic.strip():
                    st.warning("⚠️ 请输入技术主题")
                elif not st.session_state.api_key:
                    st.error("🔑 请在侧边栏输入 DeepSeek API Key")
                else:
                    st.session_state.book_outline = ""
                    st.session_state.book_chapters = []
                    with st.container():
                        ph = st.empty()
                        full = ""
                        try:
                            stream = generate_book_outline(
                                title=book_title,
                                topic=book_topic,
                                target_audience=target_audience,
                                chapter_count=chapter_count,
                                api_key=st.session_state.api_key,
                                extra_requirements=book_extra,
                            )
                            for chunk in stream:
                                full += chunk
                                ph.markdown(full + "▌")
                            ph.markdown(full)
                            st.session_state.book_outline = full
                        except Exception as e:
                            st.error(f"❌ 生成失败：{str(e)}")

        with col_outline_result:
            st.markdown("##### 📋 大纲结果")
            if st.session_state.book_outline:
                st.markdown(st.session_state.book_outline)

                st.markdown("---")
                st.markdown("##### 💾 导出")
                col_exp1, col_exp2 = st.columns(2)
                with col_exp1:
                    st.download_button(
                        "📥 下载大纲 (Markdown)",
                        data=st.session_state.book_outline,
                        file_name=f"{book_title or 'book'}_outline.md",
                        mime="text/markdown",
                        use_container_width=True,
                    )
                with col_exp2:
                    if st.button("🗑️ 清空大纲", use_container_width=True):
                        st.session_state.book_outline = ""
                        st.session_state.book_chapters = []
                        st.rerun()
            else:
                st.markdown("""
                <div style="text-align:center; padding:3rem 1rem; color:#ccc;">
                    <div style="font-size:3rem;">📚</div>
                    <div style="margin-top:1rem;">填写书籍信息并点击「生成大纲」</div>
                </div>
                """, unsafe_allow_html=True)

    # ── 4.2 章节撰写 ──
    with book_subtab2:
        col_chap_form, col_chap_result = st.columns([1, 1])

        with col_chap_form:
            st.markdown("##### ✍️ 章节设置")

            chap_book_title = st.text_input(
                "📖 书名",
                value=book_title if 'book_title' in dir() else "",
                placeholder="书名",
                key="chap_book_title",
            )

            chap_topic = st.text_input(
                "🔧 技术主题",
                value=book_topic if 'book_topic' in dir() else "",
                key="chap_topic",
            )

            col_cn, col_ct = st.columns([1, 3])
            with col_cn:
                chapter_number = st.number_input("第几章", 1, 99, 1, key="chap_num")
            with col_ct:
                chapter_title = st.text_input("章节标题", placeholder="例：DuckDB 基础查询实战", key="chap_title")

            section_input = st.text_area(
                "📑 小节标题（每行一个，可选）",
                placeholder="1.1 SELECT 基础\n1.2 WHERE 过滤\n1.3 聚合函数",
                height=100,
                key="chap_sections",
            )
            section_titles = [s.strip() for s in section_input.strip().split("\n") if s.strip()] if section_input.strip() else []

            code_style = st.selectbox(
                "🖥️ 代码风格",
                ["完整可运行（含建表+数据）", "片段示例（核心逻辑）", "伪代码（概念演示）"],
                key="chap_code_style",
            )

            chap_extra = st.text_area(
                "🎛️ 额外要求（可选）",
                placeholder="例：重点讲解窗口函数，包含性能对比...",
                height=60,
                key="chap_extra",
            )

            if st.button("✍️ 撰写章节", use_container_width=True, type="primary", key="gen_chapter"):
                if not chap_book_title.strip() or not chap_topic.strip():
                    st.warning("⚠️ 请填写书名和技术主题")
                elif not chapter_title.strip():
                    st.warning("⚠️ 请填写章节标题")
                elif not st.session_state.api_key:
                    st.error("🔑 请在侧边栏输入 DeepSeek API Key")
                else:
                    st.session_state.generated_content = ""
                    with st.container():
                        ph = st.empty()
                        full = ""
                        try:
                            stream = generate_chapter(
                                title=chap_book_title,
                                topic=chap_topic,
                                chapter_title=chapter_title,
                                chapter_number=chapter_number,
                                section_titles=section_titles,
                                outline_context=st.session_state.book_outline or "（无大纲上下文）",
                                api_key=st.session_state.api_key,
                                code_style=code_style,
                                extra_requirements=chap_extra,
                            )
                            for chunk in stream:
                                full += chunk
                                ph.markdown(full + "▌")
                            ph.markdown(full)
                            st.session_state.generated_content = full
                            # 保存到章节目录
                            st.session_state.book_chapters.append({
                                "number": chapter_number,
                                "title": chapter_title,
                                "content": full,
                            })
                        except Exception as e:
                            st.error(f"❌ 撰写失败：{str(e)}")

        with col_chap_result:
            st.markdown("##### 📄 章节内容")
            if st.session_state.generated_content:
                st.markdown(st.session_state.generated_content)

                st.markdown("---")
                col_exp = st.columns(2)
                with col_exp[0]:
                    st.download_button(
                        "📥 下载本章 (Markdown)",
                        data=st.session_state.generated_content,
                        file_name=f"chapter_{chapter_number}_{chapter_title or 'draft'}.md",
                        mime="text/markdown",
                        use_container_width=True,
                    )
                with col_exp[1]:
                    if st.button("🔄 重新生成", use_container_width=True, key="regen_chapter"):
                        st.rerun()

                # 反馈修改
                st.markdown("---")
                st.markdown("##### 🔧 迭代修改")
                feedback = st.text_area(
                    "输入修改意见",
                    placeholder="例：请在 1.2 节增加一个 JOIN 查询的例子；代码注释再详细一些...",
                    height=80,
                    key="chap_feedback",
                )
                if st.button("📝 按反馈修改", use_container_width=True, key="refine_btn"):
                    if feedback.strip() and st.session_state.api_key:
                        with st.container():
                            ph = st.empty()
                            full = ""
                            try:
                                stream = refine_chapter(
                                    st.session_state.generated_content,
                                    feedback,
                                    st.session_state.api_key,
                                )
                                for chunk in stream:
                                    full += chunk
                                    ph.markdown(full + "▌")
                                ph.markdown(full)
                                st.session_state.generated_content = full
                            except Exception as e:
                                st.error(f"❌ 修改失败：{str(e)}")
            else:
                st.markdown("""
                <div style="text-align:center; padding:3rem 1rem; color:#ccc;">
                    <div style="font-size:3rem;">✍️</div>
                    <div style="margin-top:1rem;">设置章节信息并点击「撰写章节」</div>
                </div>
                """, unsafe_allow_html=True)

            # 已撰写章节列表
            if st.session_state.book_chapters:
                st.markdown("---")
                st.markdown("##### 📚 已撰写章节")
                for ch in st.session_state.book_chapters:
                    st.markdown(f"- **第{ch['number']}章**：{ch['title']} ({len(ch['content'])} 字)")

    # ── 4.3 单个案例编写 ──
    with book_subtab3:
        col_case_form, col_case_result = st.columns([1, 1])

        with col_case_form:
            st.markdown("##### 🧪 案例设置")

            case_topic = st.text_input(
                "🔧 技术主题",
                value=book_topic if 'book_topic' in dir() else "",
                key="case_topic",
            )

            col_cnum, col_cdiff = st.columns(2)
            with col_cnum:
                case_number = st.number_input("案例编号", 1, 200, 1, key="case_num")
            with col_cdiff:
                case_difficulty = st.selectbox(
                    "🎯 难度",
                    ["入门", "进阶", "高级"],
                    key="case_diff",
                )

            case_title = st.text_input(
                "📌 案例名称",
                placeholder="例：电商订单实时分析仪表盘",
                key="case_title",
            )

            case_category = st.selectbox(
                "📂 案例分类",
                [
                    "基础查询",
                    "数据聚合与分析",
                    "多表关联",
                    "窗口函数",
                    "ETL 数据处理",
                    "性能优化",
                    "与其他系统集成",
                    "实时数据处理",
                    "数据可视化",
                    "扩展与自定义",
                ],
                key="case_category",
            )

            case_context = st.text_area(
                "📝 补充背景（可选）",
                placeholder="例：需要使用真实电商数据集，包含订单表、用户表、商品表...",
                height=60,
                key="case_context",
            )

            if st.button("🧪 生成案例", use_container_width=True, type="primary", key="gen_case"):
                if not case_topic.strip() or not case_title.strip():
                    st.warning("⚠️ 请填写技术主题和案例名称")
                elif not st.session_state.api_key:
                    st.error("🔑 请在侧边栏输入 DeepSeek API Key")
                else:
                    st.session_state.generated_content = ""
                    with st.container():
                        ph = st.empty()
                        full = ""
                        try:
                            stream = generate_case(
                                topic=case_topic,
                                case_number=case_number,
                                case_title=case_title,
                                case_category=case_category,
                                difficulty=case_difficulty,
                                api_key=st.session_state.api_key,
                                context=case_context,
                            )
                            for chunk in stream:
                                full += chunk
                                ph.markdown(full + "▌")
                            ph.markdown(full)
                            st.session_state.generated_content = full
                        except Exception as e:
                            st.error(f"❌ 生成失败：{str(e)}")

        with col_case_result:
            st.markdown("##### 📄 案例内容")
            if st.session_state.generated_content:
                st.markdown(st.session_state.generated_content)

                st.markdown("---")
                st.download_button(
                    "📥 下载案例 (Markdown)",
                    data=st.session_state.generated_content,
                    file_name=f"case_{case_number}_{case_title or 'draft'}.md",
                    mime="text/markdown",
                    use_container_width=True,
                )
            else:
                st.markdown("""
                <div style="text-align:center; padding:3rem 1rem; color:#ccc;">
                    <div style="font-size:3rem;">🧪</div>
                    <div style="margin-top:1rem;">设置案例信息并点击「生成案例」</div>
                </div>
                """, unsafe_allow_html=True)

    # ── 4.4 批量案例 ──
    with book_subtab4:
        st.markdown("##### 🔄 批量案例生成")
        st.caption("一次性规划多个案例的目录，或批量生成案例内容")

        batch_col1, batch_col2 = st.columns([1, 1])

        with batch_col1:
            batch_topic = st.text_input(
                "🔧 技术主题",
                value=book_topic if 'book_topic' in dir() else "",
                key="batch_topic",
            )

            st.markdown("###### 📋 案例规划表")
            st.caption("每行格式：编号,案例名称,分类,难度")

            batch_input = st.text_area(
                "案例列表",
                value="""1,SELECT 基础查询实战,基础查询,入门
2,WHERE 条件过滤技巧,基础查询,入门
3,聚合函数与 GROUP BY,数据聚合与分析,入门
4,多维度数据透视,数据聚合与分析,进阶
5,INNER JOIN 深度解析,多表关联,入门
6,LEFT JOIN 与数据补全,多表关联,进阶
7,ROW_NUMBER 排名分析,窗口函数,进阶
8,累计求和与移动平均,窗口函数,高级
9,CSV 批量导入管道,ETL 数据处理,入门
10,增量数据同步方案,ETL 数据处理,高级""",
                height=250,
                key="batch_input",
            )

            # 解析案例列表
            case_plan = []
            for line in batch_input.strip().split("\n"):
                parts = [p.strip() for p in line.split(",")]
                if len(parts) >= 4:
                    try:
                        case_plan.append({
                            "number": int(parts[0]),
                            "title": parts[1],
                            "category": parts[2],
                            "difficulty": parts[3],
                        })
                    except ValueError:
                        pass

            st.markdown(f"**已解析 {len(case_plan)} 个案例**")

            batch_action = st.radio(
                "选择操作",
                ["📋 生成完整案例目录", "📝 逐个生成案例内容"],
                key="batch_action",
            )

            if st.button("🚀 开始生成", use_container_width=True, type="primary", key="batch_gen"):
                if not batch_topic.strip():
                    st.warning("⚠️ 请填写技术主题")
                elif not case_plan:
                    st.warning("⚠️ 请至少添加一个案例")
                elif not st.session_state.api_key:
                    st.error("🔑 请在侧边栏输入 DeepSeek API Key")
                else:
                    if batch_action == "📋 生成完整案例目录":
                        st.session_state.generated_content = ""
                        with st.container():
                            ph = st.empty()
                            full = ""
                            try:
                                stream = batch_generate_cases(
                                    topic=batch_topic,
                                    case_plan=case_plan,
                                    api_key=st.session_state.api_key,
                                )
                                for chunk in stream:
                                    full += chunk
                                    ph.markdown(full + "▌")
                                ph.markdown(full)
                                st.session_state.generated_content = full
                            except Exception as e:
                                st.error(f"❌ 生成失败：{str(e)}")
                    else:
                        # 逐个生成
                        all_content = []
                        progress = st.progress(0)
                        for i, case in enumerate(case_plan):
                            st.markdown(f"---\n### 第 {case['number']} 例：{case['title']}")
                            with st.container():
                                ph = st.empty()
                                full = ""
                                try:
                                    stream = generate_case(
                                        topic=batch_topic,
                                        case_number=case["number"],
                                        case_title=case["title"],
                                        case_category=case["category"],
                                        difficulty=case["difficulty"],
                                        api_key=st.session_state.api_key,
                                    )
                                    for chunk in stream:
                                        full += chunk
                                        ph.markdown(full + "▌")
                                    ph.markdown(full)
                                    all_content.append(full)
                                except Exception as e:
                                    st.error(f"❌ 案例 {case['number']} 生成失败：{str(e)}")
                            progress.progress((i + 1) / len(case_plan))

                        if all_content:
                            combined = "\n\n---\n\n".join(all_content)
                            st.session_state.generated_content = combined
                            st.success(f"✅ 批量生成完成，共 {len(all_content)} 个案例")

        with batch_col2:
            st.markdown("##### 📋 生成结果")
            if st.session_state.generated_content:
                st.markdown(st.session_state.generated_content)

                st.markdown("---")
                st.download_button(
                    "📥 下载全部 (Markdown)",
                    data=st.session_state.generated_content,
                    file_name=f"{batch_topic or 'cases'}_all_cases.md",
                    mime="text/markdown",
                    use_container_width=True,
                )
            else:
                st.markdown("""
                <div style="text-align:center; padding:3rem 1rem; color:#ccc;">
                    <div style="font-size:3rem;">🔄</div>
                    <div style="margin-top:1rem;">配置案例列表后点击「开始生成」</div>
                </div>
                """, unsafe_allow_html=True)
