#!/bin/bash

echo ""
echo "╔══════════════════════════════════════════════════════════════╗"
echo "║            Red Team Automation 應用程式打包工具              ║"
echo "║                        一鍵打包程式                          ║"
echo "╚══════════════════════════════════════════════════════════════╝"
echo ""

echo "🎯 開始打包 Red Team Automation 應用程式..."
echo ""

# 檢查 Python 是否可用
if command -v python3 &> /dev/null; then
    echo "✅ 使用 Python 版本打包工具"
    python3 scripts/package-application.py --version 1.0.0
elif command -v python &> /dev/null; then
    echo "✅ 使用 Python 版本打包工具"
    python scripts/package-application.py --version 1.0.0
else
    echo "❌ Python 不可用，請安裝 Python 3.7 或更高版本"
    exit 1
fi

if [ $? -eq 0 ]; then
    echo ""
    echo "🎉 打包完成！"
    echo "📦 部署包位置: dist/RedTeamAutomation-v1.0.0/"
    echo "🗜️  壓縮檔位置: dist/RedTeamAutomation-v1.0.0.zip"
    echo ""
    echo "🚀 現在可以將部署包分發給客戶使用！"
else
    echo ""
    echo "❌ 打包失敗，請檢查錯誤訊息"
    exit 1
fi

echo ""
echo "按任意鍵繼續..."
read -n 1