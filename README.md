# windows-ui-explorer

一个面向 AI Agent 的 Windows 桌面 UI 自动化技能（Claude Code Skill）：遍历控件树、查找与操作控件、读写文本、截图、处理对话框、提取浏览器内容，并为 Delphi VCL 等 UIA 覆盖不全的应用提供 Win32 API 兜底。

只支持 Windows。

## 工具

| 工具 | 用途 |
|---|---|
| `ui_explorer.py` | 遍历控件树，生成结构化 UI 教程（只读） |
| `ui_tester.py` | 查找/点击/读取/输入/截图/热键/窗口管理/滚动/拖拽/按名称点击 |
| `handle_dialog.py` | 检测、读取、操作保存/打开/确认等对话框 |
| `read_webpage.py` | 从浏览器提取标题、正文、按钮、链接、输入框 |
| `examples/win32_menu_demo.py` | 通用 Win32/Delphi VCL 右键菜单操作示例 |

三种引擎：

- **uiautomation**：标准 Win32 / WinForms / WPF / Electron 应用的首选
- **pyautogui**：截图、坐标点击、中文输入、滚动、拖拽
- **ctypes Win32 API**：Delphi VCL、右键菜单、ListBox/ListView 等 UIA 不完整的场景

## 安装

```bash
pip install -r requirements.txt
```

OCR 为可选能力，需要额外安装 `pytesseract` 和 Tesseract；优先使用 `ui_tester.py readtext`（UIA 文本提取），更快更准。

## 作为 Claude Code Skill 使用

把本仓库放到技能目录：

```bash
git clone https://github.com/tea4go/windows-ui-explorer.git ~/.claude/skills/windows-ui-explorer
```

之后在 Claude Code 中提出「测试/操作某个 Windows 程序」即可触发该技能。入口说明见 [SKILL.md](SKILL.md)。

## 快速开始

```bash
# 列出窗口
python ui_tester.py list

# 遍历控件树，生成 UI 教程
python ui_explorer.py Notepad -o Notepad_UI教程.md

# 读取窗口全部文本
python ui_tester.py readtext --class Notepad

# 按名称点击
python ui_tester.py clickname "保存" --class Notepad

# 截图（输出 base64，便于程序消费）
python ui_tester.py screenshot --class Notepad --base64

# 枚举右键菜单项（不点击）
python examples/win32_menu_demo.py --class TAppMain --list
```

## 注意事项

- 目标窗口通常需要可见且未被最小化；部分操作会移动鼠标或抢占焦点。
- 自动化会真实点击和输入。请在测试环境或已授权的目标上运行，避免对生产系统或含敏感数据的窗口执行破坏性操作。
- 截图、控件文本和剪贴板内容可能包含隐私数据，不要把它们提交到公开日志或仓库。
- 不同应用对 UI Automation 的支持差异很大；UIA 找不到控件时，按 [SKILL.md](SKILL.md) 的决策树退到 Win32 API 或坐标操作。

## 许可证

[MIT](LICENSE)
