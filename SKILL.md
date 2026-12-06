---
name: windows-ui-explorer
description: 当需要遍历、测试或自动化 Windows UI 程序时使用。涵盖控件树遍历、UI 教程生成、控件查找点击、文本读取输入、截图（文件/base64）、图像识别、热键模拟、右键菜单操作、控件数据读取、窗口管理、对话框处理、分类元素提取、按名称点击、浏览器内容提取、原始坐标点击、鼠标移动、光标输入、文本搜索、OCR、等待文本/窗口等。适用于标准 Win32/WinForms/WPF 应用和 Delphi VCL 应用。
---

# Windows UI Explorer & Tester

## 概述

提供五个工具：
1. **ui_explorer.py** — 遍历控件树，生成 UI 教程（只读分析）
2. **ui_tester.py** — UI 测试操作工具（查找、点击、读取、输入、截图、热键、窗口管理、滚动、拖拽、元素提取、按名称点击等）
3. **handle_dialog.py** — 对话框处理工具（检测、读取、点击按钮、输入、自动关闭、等待）
4. **read_webpage.py** — 浏览器内容提取工具（标题、文本、按钮、链接、输入框）
5. **examples/win32_menu_demo.py** — Delphi VCL 右键菜单操作参考示例

三种引擎：
- **uiautomation** — 标准 Windows 应用控件树操作（主要引擎）
- **pyautogui** — 屏幕坐标操作、截图、中文输入、滚动、拖拽
- **Python ctypes Win32 API** — 原生系统调用，Delphi VCL 应用必选

## 前置依赖

```bash
uv pip install uiautomation pyautogui pyperclip --system
```

---

## 一、场景决策树

根据目标应用类型和操作类型，选择正确的工具：

```
目标应用是什么类型？
├── 标准 Win32 / WinForms / WPF / 浏览器 / Electron
│   ├── 查找/读取/点击控件 → ui_tester.py (uiautomation)
│   ├── 截图 → ui_tester.py screenshot (--base64 输出 base64)
│   ├── 输入中文 → ui_tester.py type --clipboard
│   ├── 在光标位置输入 → ui_tester.py typetext
│   ├── 发送热键 → ui_tester.py hotkey
│   ├── 图像识别 → ui_tester.py imgclick
│   ├── 窗口管理（聚焦/最小/最大/关闭） → ui_tester.py window
│   ├── 滚动 → ui_tester.py scroll
│   ├── 拖拽 → ui_tester.py drag
│   ├── 原始坐标点击（左/右/中键） → ui_tester.py clickcoord
│   ├── 鼠标移动（不点击） → ui_tester.py mousemove
│   ├── 分类提取UI元素（按钮/链接/标签等） → ui_tester.py elements
│   ├── 读取窗口全部文本 → ui_tester.py readtext
│   ├── 按名称点击元素（无需坐标） → ui_tester.py clickname
│   ├── 查找文本坐标（不点击） → ui_tester.py findtext
│   ├── 等待文本/窗口出现 → ui_tester.py wait --text / --window-title
│   ├── 处理对话框（保存/打开/确认/消息框） → handle_dialog.py
│   ├── 读取浏览器内容 → read_webpage.py
│   └── OCR 区域读取 → ui_tester.py readocr（需 Tesseract）
│
└── Delphi VCL / 不支持 UI Automation 的应用
    ├── 右键菜单操作 → ctypes Win32 API（SendInput + GetMenuStringW）
    ├── 读取控件数据 → ctypes Win32 API（SendMessage LB_GETTEXT / LVM_GETITEM）
    ├── 点击控件 → ctypes Win32 API（SendInput）或 ui_tester.py clickcoord
    ├── 截图确认 → ui_tester.py screenshot + 图像分析
    └── 遍历子控件 → ctypes Win32 API（EnumChildWindows）
```

### 快速判断标准

| 判断条件 | 结论 |
|---------|------|
| `ui_tester.py find --class XXX` 能找到控件 | 用 uiautomation |
| 目标是记事本、浏览器、标准对话框 | 用 uiautomation |
| 目标是 Delphi VCL 应用（如 TAppMain） | 用 ctypes Win32 API |
| 需要操作右键弹出菜单 | 用 ctypes Win32 API |
| 需要读取 ListBox/ListView 内容 | 用 ctypes Win32 API |
| `ui_tester.py list` 看不到目标窗口的子控件 | 用 ctypes Win32 API |
| 需要截图后人工确认 | 用 pyautogui screenshot |
| 需要处理弹出对话框 | 用 handle_dialog.py |
| 需要读取浏览器页面内容 | 用 read_webpage.py |
| 需要点击按钮但不知道坐标 | 用 ui_tester.py clickname |

---

## 二、工具选择详细指南

### 2.1 uiautomation — 标准 Windows 应用首选

**适用**: 记事本、浏览器、标准 Win32 对话框、WPF、WinForms、Electron

```bash
# 列出窗口
python ui_tester.py list
python ui_tester.py list --filter notepad

# 查找控件
python ui_tester.py find --class Notepad
python ui_tester.py find --class Notepad --name "文件"
python ui_tester.py find --class Notepad --type Edit --children

# 点击控件
python ui_tester.py click --class Notepad --name "文件"
python ui_tester.py click --class Notepad --name "文件" --right

# 读取控件
python ui_tester.py read --class Notepad --type Edit
python ui_tester.py read --class Notepad --type Edit --value

# 输入文本
python ui_tester.py type --class Notepad --type Edit --text "你好"

# 截图
python ui_tester.py screenshot
python ui_tester.py screenshot --class Notepad -o test.png

# 热键
python ui_tester.py hotkey ctrl c
python ui_tester.py hotkey alt f4

# 等待
python ui_tester.py wait --class Notepad --name "确定" --timeout 10

# 图像识别
python ui_tester.py imgclick button.png --confidence 0.8
```

**限制**:
- Delphi VCL 控件树不完整（FindControl 会超时）
- 无法操作右键弹出菜单（#32768）
- 中文窗口名可能因编码问题找不到

### 2.2 pyautogui — 截图和屏幕操作补充

**适用**: 所有应用的截图、图像识别点击、中文输入、滚动、拖拽

```bash
# 截图（最常用）
python ui_tester.py screenshot                          # 全屏
python ui_tester.py screenshot --class Notepad          # 窗口截图
python ui_tester.py screenshot --region 100,200,300,400 # 区域截图

# 中文输入
python ui_tester.py type --class Notepad --type Edit --text "你好"

# 滚动
python ui_tester.py scroll up 5                         # 向上滚5格
python ui_tester.py scroll down 3                       # 向下滚3格

# 拖拽
python ui_tester.py drag 100 100 500 300                # 拖拽 (100,100)→(500,300)
python ui_tester.py drag 100 100 500 300 --duration 1.0 # 慢速拖拽
```

**限制**:
- 右键点击坐标会偏移（pyautogui 内部做绝对坐标转换导致）
- 鼠标点击可能被 UIPI 限制
- `FAILSAFE` 保护：鼠标移到左上角会中止

### 2.3 窗口管理 — 新增

**适用**: 聚焦、最小化、最大化、关闭窗口，获取当前活跃窗口

```bash
# 获取当前活跃窗口
python ui_tester.py window --active

# 聚焦窗口（按标题）
python ui_tester.py window --title "Chrome" --focus

# 聚焦窗口（按类名）
python ui_tester.py window --class Notepad --focus

# 最小化 / 最大化 / 关闭
python ui_tester.py window --title "Chrome" --minimize
python ui_tester.py window --title "Chrome" --maximize
python ui_tester.py window --title "Calculator" --close
```

### 2.4 分类提取 UI 元素 — 新增

**适用**: 获取窗口内所有交互元素的分类列表（含坐标）

```bash
# 提取所有交互元素
python ui_tester.py elements --class Notepad

# 仅提取按钮
python ui_tester.py elements --class Notepad --buttons

# 仅提取链接
python ui_tester.py elements --class Chrome --links

# JSON 格式输出
python ui_tester.py elements --class Notepad --json
```

返回分类：buttons、links、menu_items、tabs、checkboxes、radio_buttons、text_fields、dropdowns、list_items、other。

### 2.5 读取窗口全部文本 — 新增

**适用**: 快速提取窗口内所有可见文本（无需截图）

```bash
# 按类名读取
python ui_tester.py readtext --class Notepad

# 按标题读取
python ui_tester.py readtext --wnd-name "Chrome"
```

使用 UI Automation 提取实际文本数据，比截图+OCR 更快更准确。

### 2.6 按名称点击元素 — 新增

**适用**: 通过元素名称/文本直接点击，无需知道坐标

```bash
# 点击指定名称的元素
python ui_tester.py clickname "Save"
python ui_tester.py clickname "OK" --class Notepad

# 按类型过滤
python ui_tester.py clickname "File" --type MenuItem

# 精确匹配
python ui_tester.py clickname "OK" --exact

# 枚举所有可点击元素
python ui_tester.py clickname --list
python ui_tester.py clickname --list --class Chrome
```

支持的可点击类型：Button、Hyperlink、MenuItem、TabItem、ListItem、CheckBox、RadioButton、TreeItem。

点击前延迟：
```bash
python ui_tester.py clickname "Save" --delay 2              # 等待2秒后再点击
```

### 2.10 原始坐标点击 — 新增

**适用**: 直接在屏幕坐标点击，不依赖 UI Automation

```bash
# 左键单击
python ui_tester.py clickcoord 500 300

# 右键点击
python ui_tester.py clickcoord 500 300 --button right

# 中键点击
python ui_tester.py clickcoord 500 300 --button middle

# 双击
python ui_tester.py clickcoord 500 300 --clicks 2

# 三击
python ui_tester.py clickcoord 500 300 --clicks 3
```

### 2.11 鼠标移动 — 新增

**适用**: 移动鼠标到指定坐标，不点击

```bash
# 移动鼠标（默认0.2秒动画）
python ui_tester.py mousemove 500 300

# 慢速移动
python ui_tester.py mousemove 500 300 --duration 1.0
```

### 2.12 光标位置输入 — 新增

**适用**: 在当前光标/焦点位置直接输入文本，无需指定窗口

```bash
# 输入英文
python ui_tester.py typetext "Hello World"

# 输入中文（自动通过剪贴板）
python ui_tester.py typetext "你好世界"

# 自定义按键间隔
python ui_tester.py typetext "Hello" --interval 0.05
```

### 2.13 查找文本坐标 — 新增

**适用**: 搜索文本并返回坐标位置（不点击）

```bash
# 在所有窗口中搜索
python ui_tester.py findtext "Login"

# 在指定窗口中搜索
python ui_tester.py findtext "Login" --class Chrome

# JSON 格式输出
python ui_tester.py findtext "Login" --class Chrome --json
```

返回：文本名称、中心坐标、边界矩形、所属窗口。

### 2.14 等待文本/窗口出现 — 新增

**适用**: 轮询等待特定文本或窗口出现

```bash
# 等待文本出现
python ui_tester.py wait --text "Ready" --class MyApp
python ui_tester.py wait --text "Ready" --timeout 30

# 等待窗口出现（按标题部分匹配）
python ui_tester.py wait --window-title "Notepad"
python ui_tester.py wait --window-title "Save As" --timeout 5
```

### 2.15 OCR 区域读取 — 新增

**适用**: 通过 Tesseract OCR 读取屏幕区域文本（需要额外安装）

```bash
# OCR 读取指定区域
python ui_tester.py readocr 100 200 300 400

# 指定语言
python ui_tester.py readocr 100 200 300 400 --lang eng
python ui_tester.py readocr 100 200 300 400 --lang chi_sim+eng
```

OCR 安装方法：
```bash
pip install pytesseract
# 下载 Tesseract OCR: https://github.com/UB-Mannheim/tesseract/wiki
```

注意：OCR 为可选功能。推荐优先使用 `readtext`（UI Automation 文本提取），更快更准确。

### 2.16 截图 base64 输出 — 新增

**适用**: 输出 base64 编码的截图到 stdout，便于程序化消费

```bash
# 全屏截图 base64
python ui_tester.py screenshot --base64

# 区域截图 base64
python ui_tester.py screenshot --region 100,200,300,400 --base64

# 窗口截图 base64
python ui_tester.py screenshot --class Notepad --base64
```

### 2.7 对话框处理 — 新增

**适用**: 保存/打开对话框、消息框、确认框、警告框等

```bash
# 列出所有对话框
python handle_dialog.py list

# 读取对话框内容（标题、消息、按钮、文本框、复选框）
python handle_dialog.py read
python handle_dialog.py read --json

# 点击按钮
python handle_dialog.py click "OK"
python handle_dialog.py click "Save"
python handle_dialog.py click "确定"

# 在文本框中输入
python handle_dialog.py type "myfile.txt"
python handle_dialog.py type "C:\path\to\file" --field 0

# 自动关闭（按顺序尝试 OK/Close/Cancel/确定/关闭/取消，最后尝试 ESC）
python handle_dialog.py dismiss

# 等待对话框出现
python handle_dialog.py wait --timeout 10
python handle_dialog.py wait "Save As" --timeout 5
```

### 2.8 浏览器内容提取 — 新增

**适用**: 从 Chrome、Firefox、Edge、Brave、Opera、Vivaldi、Arc 等浏览器提取页面内容

```bash
# 读取当前活跃浏览器
python read_webpage.py

# 指定浏览器
python read_webpage.py --title "Chrome"

# 包含按钮（含点击坐标）
python read_webpage.py --title "Chrome" --buttons

# 包含链接（含 URL 和坐标）
python read_webpage.py --title "Chrome" --links

# 完整提取（按钮+链接+输入框+图片）
python read_webpage.py --title "Chrome" --full

# JSON 格式输出
python read_webpage.py --title "Chrome" --json
```

提取内容分类：标题、标题文本、正文内容、按钮（含坐标）、链接（含 URL 和坐标）、输入框（含当前值）、图片。

### 2.9 Python ctypes Win32 API — Delphi VCL 应用必选

**适用**: Delphi VCL 应用（如 TAppMain 等）、右键菜单、控件数据读取

#### 完整的 ctypes 脚本模板

每次使用 ctypes Win32 API 时，**必须**先设置 argtypes/restype，否则参数会静默损坏：

```python
import ctypes, ctypes.wintypes, time

user32 = ctypes.windll.user32

# ★ 必须设置类型签名（省略任何一个都会导致参数损坏）
user32.FindWindowW.argtypes = [ctypes.c_wchar_p, ctypes.c_wchar_p]
user32.FindWindowW.restype = ctypes.wintypes.HWND
user32.GetWindowRect.argtypes = [ctypes.wintypes.HWND, ctypes.POINTER(ctypes.wintypes.RECT)]
user32.GetWindowRect.restype = ctypes.c_bool
user32.GetWindowTextW.argtypes = [ctypes.wintypes.HWND, ctypes.c_wchar_p, ctypes.c_int]
user32.GetWindowTextW.restype = ctypes.c_int
user32.GetClassNameW.argtypes = [ctypes.wintypes.HWND, ctypes.c_wchar_p, ctypes.c_int]
user32.GetClassNameW.restype = ctypes.c_int
user32.SendMessageW.argtypes = [ctypes.wintypes.HWND, ctypes.c_uint, ctypes.c_void_p, ctypes.c_void_p]
user32.SendMessageW.restype = ctypes.c_void_p
user32.SetCursorPos.argtypes = [ctypes.c_int, ctypes.c_int]
user32.SetCursorPos.restype = ctypes.c_bool
user32.ShowWindow.argtypes = [ctypes.wintypes.HWND, ctypes.c_int]
user32.ShowWindow.restype = ctypes.c_bool
user32.SetForegroundWindow.argtypes = [ctypes.wintypes.HWND]
user32.SetForegroundWindow.restype = ctypes.c_bool

# SendInput 结构体
class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ('dx', ctypes.c_long), ('dy', ctypes.c_long),
        ('mouseData', ctypes.c_ulong), ('dwFlags', ctypes.c_ulong),
        ('time', ctypes.c_ulong),
        ('dwExtraInfo', ctypes.POINTER(ctypes.c_ulong)),  # ★ 不是 c_void_p
    ]
class INPUT(ctypes.Structure):
    class _U(ctypes.Union):
        _fields_ = [('mi', MOUSEINPUT)]
    _fields_ = [('type', ctypes.c_ulong), ('input', _U)]

def send_mouse(flags):
    inp = INPUT()
    inp.type = 0  # INPUT_MOUSE
    inp.input.mi.dwFlags = flags
    extra = ctypes.c_ulong(0)
    inp.input.mi.dwExtraInfo = ctypes.pointer(extra)
    user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(inp))
```

#### 常见操作速查

| 操作 | 核心 API | 关键参数 |
|------|---------|---------|
| 查找窗口 | `FindWindowW(class, None)` | 类名如 `TAppMain` |
| 查找对话框 | `FindWindowW(None, title)` | 按标题查找 |
| 激活窗口 | `ShowWindow(hwnd, 9)` + `SetForegroundWindow` | 9 = SW_RESTORE |
| 鼠标左键 | `SendInput` flags `0x0002`/`0x0004` | LEFTDOWN/LEFTUP |
| 鼠标右键 | `SendInput` flags `0x0008`/`0x0010` | RIGHTDOWN/RIGHTUP |
| 检测弹出菜单 | `FindWindowW("#32768", None)` | #32768 是菜单窗口类 |
| 获取菜单句柄 | `SendMessageW(menu_hwnd, 0x01E1, 0, 0)` | MN_GETHMENU |
| 枚举菜单项文本 | `GetMenuStringW(hmenu, index, buf, 256, 0x0400)` | MF_BYPOSITION |
| 菜单项精确坐标 | `GetMenuItemRect(owner, hmenu, index, &rect)` | 需要菜单拥有者窗口 |
| 枚举子窗口 | `EnumChildWindows(hwnd, callback, 0)` | callback 返回 True 继续 |
| 读取 ListBox | `SendMessageW(hwnd, LB_GETCOUNT, 0, 0)` + `LB_GETTEXT` | LB_GETCOUNT=0x018B, LB_GETTEXT=0x0189 |
| 读取控件类名 | `GetClassNameW(hwnd, buf, 256)` | 区分 TListBox/TListView/TPanel |
| 键盘按键 | `SendInput` INPUT_KEYBOARD | Vk: ESC=0x1B, Enter=0x0D |

#### 右键菜单操作完整流程

```python
# 1. 激活窗口
hwnd = user32.FindWindowW('TAppMain', None)
user32.ShowWindow(hwnd, 9)
time.sleep(0.3)
user32.SetForegroundWindow(hwnd)
time.sleep(0.5)

# 2. 右键点击
user32.SetCursorPos(x, y)
time.sleep(0.05)
send_mouse(0x0008)  # RIGHTDOWN
time.sleep(0.05)
send_mouse(0x0010)  # RIGHTUP
time.sleep(0.3)

# 3. 获取菜单句柄和枚举菜单项
menu = user32.FindWindowW('#32768', None)
hmenu = user32.SendMessageW(menu, 0x01E1, 0, 0)  # MN_GETHMENU
count = user32.GetMenuItemCount(hmenu)
for i in range(count):
    buf = ctypes.create_unicode_buffer(256)
    user32.GetMenuStringW(hmenu, i, buf, 256, 0x0400)
    print(f'[{i}] {buf.value}')

# 4. 精确点击目标菜单项
item_rect = ctypes.wintypes.RECT()
user32.GetMenuItemRect(hwnd, hmenu, target_index, ctypes.byref(item_rect))
cx = (item_rect.left + item_rect.right) // 2
cy = (item_rect.top + item_rect.bottom) // 2
user32.SetCursorPos(cx, cy)
time.sleep(0.03)
send_mouse(0x0002)  # LEFTDOWN
time.sleep(0.03)
send_mouse(0x0004)  # LEFTUP
```

#### 读取 Delphi VCL 控件数据

```python
WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.wintypes.HWND, ctypes.wintypes.LPARAM)

# 枚举所有子控件
children = []
def enum_child(child, lp):
    buf = ctypes.create_unicode_buffer(256)
    user32.GetClassNameW(child, buf, 256)
    cls = buf.value
    user32.GetWindowTextW(child, buf, 256)
    txt = buf.value
    children.append((child, cls, txt))
    return True
user32.EnumChildWindows.argtypes = [ctypes.wintypes.HWND, WNDENUMPROC, ctypes.wintypes.LPARAM]
user32.EnumChildWindows(hwnd, WNDENUMPROC(enum_child), 0)

# 读取 TListBox 内容
for child, cls, txt in children:
    if cls == 'TListBox':
        count = user32.SendMessageW(child, 0x018B, 0, 0)  # LB_GETCOUNT
        for i in range(count):
            buf = ctypes.create_unicode_buffer(1024)
            user32.SendMessageW(child, 0x0189, i, ctypes.addressof(buf))  # LB_GETTEXT
            print(buf.value)
```

---

## 三、UI 教程生成 (ui_explorer.py)

```bash
python ui_explorer.py <窗口类名或标题> [--depth 6] [-o FILE] [--menu] [--screenshot]
```

输出 7 个章节：窗口概览、控件树、菜单功能、工具栏按钮、输入控件、面板与分组、快捷键汇总。

---

## 四、参考示例

### examples/win32_menu_demo.py

通用的 Win32/Delphi VCL 右键菜单操作示例，演示：
- 按窗口类名激活窗口
- 右键点击标题栏 → 检测弹出菜单 → 枚举菜单项
- 按文本精确点击菜单项

```bash
python examples/win32_menu_demo.py --class TAppMain --item "关于"
```

---

## 五、推荐工作流

### 标准应用操作流程

1. **读取窗口** — `ui_tester.py readtext --class XXX` 提取窗口全部文本（快速了解状态）
2. **提取元素** — `ui_tester.py elements --class XXX` 获取按钮/链接等交互元素（含坐标）
3. **截图确认**（如需要） — `ui_tester.py screenshot --class XXX` 查看视觉布局
4. **执行操作** — 按名称点击 `clickname "OK"` 或按坐标点击 `click --class XXX --name "按钮"`
5. **处理对话框** — `handle_dialog.py` 处理弹出的保存/确认对话框
6. **验证结果** — 再次读取窗口文本确认操作生效

### 浏览器操作流程

1. **提取内容** — `read_webpage.py --title Chrome` 读取页面内容
2. **查看元素** — `read_webpage.py --title Chrome --buttons --links` 获取可交互元素
3. **点击操作** — `ui_tester.py clickname "Submit" --class Chrome` 按名称点击

---

## 六、注意事项与踩坑记录

### ctypes 必须设置 argtypes/restype

```python
# ★ 错误：不设置类型签名，SetCursorPos(500,500) 实际落到 (1260,130)
user32.SetCursorPos(500, 500)  # 参数静默损坏！

# ★ 正确：先设置类型签名
user32.SetCursorPos.argtypes = [ctypes.c_int, ctypes.c_int]
user32.SetCursorPos.restype = ctypes.c_bool
user32.SetCursorPos(500, 500)  # 正确移动到 (500,500)
```

### INPUT 结构体 dwExtraInfo 必须用 POINTER(c_ulong)

```python
# ★ 错误：内存布局不对
('dwExtraInfo', ctypes.c_void_p)

# ★ 正确
('dwExtraInfo', ctypes.POINTER(ctypes.c_ulong))
```

### SendMessageW 参数类型

```python
# ★ 不要用 ctypes.wparam / ctypes.lparam（不存在）
# ★ 正确：用 c_void_p
user32.SendMessageW.argtypes = [ctypes.wintypes.HWND, ctypes.c_uint, ctypes.c_void_p, ctypes.c_void_p]
user32.SendMessageW.restype = ctypes.c_void_p
```

### uiautomation 中文窗口名编码问题

```python
# 可能因 GBK 编码导致 FindControl 超时
wnd = auto.WindowControl(searchDepth=1, Name='示例应用')  # 可能超时

# 替代方案：用 ctypes FindWindowW 按类名查找
hwnd = user32.FindWindowW('TAppMain', None)
```

### pyautogui 右键点击坐标偏移

pyautogui 内部 `_sendMouseEvent` 会做绝对坐标转换，导致右键点击落在错误位置。**Delphi VCL 应用的右键菜单操作必须用 ctypes SendInput**。

### 通用注意事项

- 目标窗口必须可见且未被最小化
- `hotkey` 和 `imgclick` 受 pyautogui FAILSAFE 保护（鼠标移到左上角中止）
- 中文输入通过剪贴板自动处理（pyperclip + Ctrl+V）
- `searchDepth` 不要设太大，影响性能
- 截图后用图像分析确认操作结果是最可靠的方式
- `readtext` 和 `elements` 使用 UI Automation 提取，比 OCR 更快更准
