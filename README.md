# ✍️ 智能写作辅助工具

> 基于 DeepSeek 大语言模型 + Streamlit 的多模式智能写作助手

[![Streamlit App](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://share.streamlit.io/)

## 🌟 功能总览

### 四大写作分析模式

| 模式 | 定位 | 核心能力 |
|------|------|----------|
| 📚 **学术写作** | 论文 / 研究报告 / 学位论文 | 规范检查、逻辑优化、引用建议、术语一致性 |
| 📢 **营销文案** | 品牌文案 / 广告 / 社交媒体 | 吸引力评估、多版本方案、A/B 测试建议 |
| 🎨 **创意写作** | 小说 / 散文 / 诗歌 / 剧本 | 风格感知、叙事分析、意象打磨、文学技法 |
| 💼 **商务写作** | 邮件 / 报告 / 提案 / 简报 | 专业度评估、格式规范、读者适配 |

### 📚 技术书籍写作（新增）

| 子功能 | 用途 |
|--------|------|
| 📋 **书籍大纲** | 输入书名/主题/读者 → 生成完整大纲 |
| ✍️ **章节撰写** | 自动生成完整章节 + 反馈迭代修改 |
| 🧪 **案例编写** | 场景→数据→代码→结果→举一反三 |
| 🔄 **批量案例** | 预设案例列表 → 一键批量生成 |

### 🎨 其他功能

- **个人风格分析**：上传多篇作品，生成「写作风格画像」
- **写作素材库**：学术模板、AIDA 公式、三幕式结构、商务句式速查
- **流式实时输出**：逐字显示，无需等待
- **多语言**：中/英/日/韩 自动识别与回复
- **下载导出**：每个章节/案例可下载 Markdown

---

## 🚀 部署到 Streamlit Cloud（免费）

### 前置准备

1. 拥有 **GitHub** 账号
2. 拥有 **DeepSeek API Key**（在 [platform.deepseek.com](https://platform.deepstepk.com) 注册获取）

### 步骤一：Fork / 上传到 GitHub

```bash
# 方式 A：直接在 GitHub 创建仓库并上传
# 方式 B：命令行操作
git init
git add .
git commit -init "智能写作辅助工具"
git remote add origin https://github.com/YOUR_USERNAME/smart-writing-assistant.git
git push -u origin main
```

确保仓库根目录包含以下文件：
```
├── app.py
├── requirements.txt
├── .streamlit/
│   └── config.toml
└── utils/
    ├── __init__.py
    ├── deepseek_client.py
    └── book_writer.py
```

### 步骤二：部署到 Streamlit Cloud

1. 打开 [share.streamlit.io](https://share.streamlit.io)
2. 点击 **"New app"**
3. 填写配置：
   - **Repository**：选择你的 GitHub 仓库
   - **Branch**：`main`
   - **Main file path**：`app.py`
4. 点击 **"Advanced settings"**，在 **Secrets** 中填入：
   ```toml
   DEEPSEEK_API_KEY = "sk-xxxxxxxxxxxxxxxx"
   ```
5. 点击 **"Deploy"**

### 步骤三：访问应用

部署完成后，你会获得一个类似这样的地址：
```
https://YOUR_APP_NAME.streamlit.app
```

> ⏱️ 首次部署约需 2-5 分钟（安装依赖）

---

## 🖥️ 本地运行

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 配置 API Key（任选一种）
# 方式 A：环境变量
export DEEPSEEK_API_KEY="sk-xxxxxxxx"
# 方式 B：.env 文件
cp .env.example .env && 编辑填入 Key

# 3. 启动
streamlit run app.py
```

Windows 用户可直接双击 `start.bat`。

---

## 📁 项目结构

```
smart-writing-assistant/
├── app.py                          # 主应用（Streamlit 前端）
├── requirements.txt                # Python 依赖
├── start.bat                       # Windows 启动脚本
├── start.sh                        # Linux/macOS 启动脚本
├── .env.example                    # 环境变量模板
├── .gitignore
├── .streamlit/
│   ├── config.toml                 # Streamlit 主题配置
│   └── secrets.toml.example        # Secrets 模板
├── utils/
│   ├── __init__.py
│   ├── deepseek_client.py          # DeepSeek API + 四模式提示词
│   └── book_writer.py              # 技术书籍写作模块
└── README.md
```

---

## ⚙️ 环境变量

| 变量名 | 必填 | 说明 |
|--------|------|------|
| `DEEPSEEK_API_KEY` | ✅ | DeepSeek API Key |

支持三种配置方式（优先级从高到低）：
1. Streamlit Cloud Secrets（推荐云部署）
2. 环境变量
3. 应用内侧边栏输入

---

## 🎯 差异化定位

| 对比维度 | 通用 AI 对话 | 本工具 |
|----------|------------|--------|
| 分析框架 | 无固定结构 | 每模式独立分析维度 |
| 输出格式 | 自由文本 | 结构化报告（问题/建议/优化版本） |
| 专业深度 | 泛化处理 | 针对学术/营销/创意/商务/技术书籍深耕 |
| 辅助功能 | 无 | 风格分析、素材库、历史记录、批量生成 |

---

## 🛣️ Roadmap

- [x] 四模式写作分析
- [x] 技术书籍写作（大纲/章节/案例/批量）
- [x] Streamlit Cloud 部署
- [ ] 支持文件上传（PDF/DOCX/TXT）
- [ ] 写作历史对比（修改前后 diff）
- [ ] 导出分析报告（PDF）
- [ ] 多轮对话式深度优化
- [ ] 自定义写作模式（用户定义提示词）

---

## 📄 License

MIT License
