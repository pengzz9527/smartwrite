#!/bin/bash
# 智能写作辅助工具 - 启动脚本

set -e

echo "🚀 智能写作辅助工具 - 启动中..."
echo ""

# 检查 Python
if ! command -v python3 &> /dev/null; then
    echo "❌ 未找到 python3，请先安装 Python 3.9+"
    exit 1
fi

# 安装依赖
if [ ! -d "venv" ]; then
    echo "📦 创建虚拟环境..."
    python3 -m venv venv
fi

source venv/bin/activate

echo "📦 安装/更新依赖..."
pip install -q -r requirements.txt

# 检查 API Key
if [ -f ".env" ]; then
    export $(grep -v '^#' .env | xargs)
fi

if [ -z "$DEEPSEEK_API_KEY" ]; then
    echo ""
    echo "⚠️  未检测到 DEEPSEEK_API_KEY"
    echo "   可在启动后的侧边栏中输入，或创建 .env 文件："
    echo "   cp .env.example .env"
    echo ""
fi

echo "🌐 启动 Streamlit..."
echo "   访问 http://localhost:8501"
echo ""

streamlit run app.py --server.port 8501
