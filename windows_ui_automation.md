# Windows UI 自动化工具对比：UIAutomationClient vs PyAutoGUI

## 一、概述

| 维度 | UIAutomationClient (uiautomation) | PyAutoGUI |
|------|-----------------------------------|-----------|
| **原理** | 通过 Windows UI Automation API 访问 UI 控件树 | 通过屏幕坐标模拟鼠标键盘操作 |
| **定位方式** | 控件属性（名称、类型、类名、自动化 ID） | 屏幕坐标 (x, y) 或图像匹配 |
| **平台** | 仅 Windows | 跨平台 (Windows/Mac/Linux) |
| **安装** | `pip install uiautomation` | `pip install pyautogui` |
| **依赖** | comtypes（自动安装） | pyscreeze, pymsgbox 等（自动安装） |
| **适用场景** | Windows 桌面应用自动化测试 | 跨平台快速脚本、简单重复操作 |

## 二、UIAutomationClient 教程

### 2.1 核心概念

Windows UI Automation 是微软提供的无障碍框架，每个 UI 元素都是一棵控件树中的节点，拥有：
- **ControlType**：按钮、文本框、窗口、菜单等
- **Name**：控件的显示名称
- **ClassName**：控件的窗口类名
- **AutomationId**：开发者为控件指定的唯一标识

### 2.2 基础用法

```python
import uiautomation as auto

# ---- 查找窗口 ----
# 按 类名+标题 查找窗口
window = auto.WindowControl(ClassName='Notepad', Name='无标题 - 记事本')
# 或按 子字符串匹配
window = auto.WindowControl(searchDepth=1, SubName='记事本')

# ---- 查找控件 ----
# 按类型+名称查找按钮
btn = window.ButtonControl(Name='确定')
# 按自动化 ID 查找
edit = window.EditControl(AutomationId='15')

# ---- 读取属性 ----
print(btn.Name)          # 控件名称
print(btn.ControlTypeName)  # 控件类型：Button, Edit, Window...
print(btn.ClassName)     # 窗口类名
print(btn.BoundingRectangle)  # 位置矩形 (left, top, right, bottom)
print(btn.IsEnabled)     # 是否可用
print(btn.IsOffscreen)   # 是否在屏幕外

# ---- 执行操作 ----
btn.Click()              # 点击按钮
btn.GetInvokePattern().Invoke()  # 通过 Invoke 模式触发
edit.SendKeys('Hello')   # 输入文本
edit.GetValuePattern().Value = '新内容'  # 直接设置值（不需要焦点）
window.SetFocus()        # 激活窗口

# ---- 遍历控件树 ----
for child in window.GetChildren():
    print(f'{child.ControlTypeName}: {child.Name}')
```

### 2.3 在 AI Skill 中使用

```python
"""AI Skill 示例：操作示例应用（TAppMain）"""
import uiautomation as auto
import time

def find_app():
    """查找示例应用主窗口"""
    return auto.WindowControl(ClassName='TAppMain', searchDepth=1)

def click_app_button(button_name):
    """点击示例应用中的按钮"""
    win = find_app()
    if not win.Exists(3):  # 等待3秒
        raise Exception('示例应用窗口未找到')
    btn = win.PaneControl(Name=button_name, searchDepth=8)
    if btn.Exists(1):
        btn.Click()
        return True
    return False

def read_app_status():
    """读取示例应用状态栏文本"""
    win = find_app()
    # 通过控件类型定位状态栏
    status = win.TextControl(AutomationId='StatusBar', searchDepth=8)
    if status.Exists(1):
        return status.Name
    return ''

# 遍历示例应用所有按钮，生成按钮列表
def list_app_buttons():
    win = find_app()
    buttons = []
    for panel in win.GetChildren():
        for child in panel.GetChildren():
            if child.ControlTypeName == 'PaneControl' and child.Name:
                buttons.append(child.Name)
    return buttons
```

### 2.4 控件检查工具

开发时需要知道控件的属性，可用以下工具：
- **Accessibility Insights**（微软官方）：`https://accessibilityinsights.io/`
- **Inspect.exe**（Windows SDK 自带）
- **Automation Spy**：`https://github.com/ddeltasolutions/Automation-Spy`

## 三、PyAutoGUI 教程

### 3.1 核心概念

PyAutoGUI 通过模拟鼠标移动、点击、键盘输入来操作 GUI，不关心控件类型，只看屏幕上的位置。

### 3.2 基础用法

```python
import pyautogui

# ---- 安全设置 ----
pyautogui.FAILSAFE = True   # 鼠标移到屏幕左上角(0,0)时中止程序
pyautogui.PAUSE = 0.1       # 每次操作后暂停0.1秒

# ---- 屏幕信息 ----
width, height = pyautogui.size()      # 屏幕分辨率
x, y = pyautogui.position()           # 当前鼠标位置

# ---- 鼠标操作 ----
pyautogui.click(x=100, y=200)         # 左键点击
pyautogui.rightClick(x=100, y=200)    # 右键点击
pyautogui.doubleClick(x=100, y=200)   # 双击
pyautogui.moveTo(x=500, y=300, duration=0.5)  # 平滑移动
pyautogui.dragTo(x=600, y=400, duration=0.3)  # 拖拽
pyautogui.scroll(-3, x=100, y=200)    # 滚轮向下

# ---- 键盘操作 ----
pyautogui.typewrite('Hello World', interval=0.05)  # 英文输入
pyautogui.press('enter')
pyautogui.hotkey('ctrl', 'c')         # 组合键
pyautogui.hotkey('ctrl', 'alt', 'shift', 'k')

# ---- 中文输入（需配合剪贴板） ----
import pyperclip
pyperclip.copy('你好世界')
pyautogui.hotkey('ctrl', 'v')

# ---- 图像识别 ----
# 截屏并定位图像位置
pos = pyautogui.locateOnScreen('button.png', confidence=0.9)
if pos:
    center = pyautogui.center(pos)
    pyautogui.click(center)

# 等待图像出现（轮询）
pos = pyautogui.locateOnScreen('button.png', confidence=0.9)
# 或自己写等待循环
```

### 3.3 在 AI Skill 中使用

```python
"""AI Skill 示例：用 PyAutoGUI 操作示例应用"""
import pyautogui
import pyperclip
import time

def send_hotkey_ctrl_alt_shift_k():
    """模拟 Ctrl+Alt+Shift+K 热键"""
    pyautogui.hotkey('ctrl', 'alt', 'shift', 'k')

def click_at_image(image_path, confidence=0.9, timeout=5):
    """点击屏幕上匹配的图像"""
    start = time.time()
    while time.time() - start < timeout:
        pos = pyautogui.locateOnScreen(image_path, confidence=confidence)
        if pos:
            center = pyautogui.center(pos)
            pyautogui.click(center)
            return True
        time.sleep(0.5)
    return False

def type_chinese(text):
    """输入中文（通过剪贴板）"""
    pyperclip.copy(text)
    pyautogui.hotkey('ctrl', 'v')
```

## 四、核心对比

### 4.1 定位精度

| 场景 | UIAutomationClient | PyAutoGUI |
|------|-------------------|-----------|
| 按钮位置变化 | 自动找到（按名称/ID） | 失败（坐标不对） |
| DPI 缩放变化 | 不受影响 | 坐标偏移 |
| 窗口被遮挡 | 仍可操作 | 无法操作 |
| 多显示器 | 不受影响 | 需计算偏移坐标 |
| 对话框弹出 | 可捕获新窗口 | 需截图识别 |

### 4.2 能力对比

| 能力 | UIAutomationClient | PyAutoGUI |
|------|-------------------|-----------|
| 读取控件文本 | 直接读取 `.Name` | 需 OCR 或截图 |
| 获取窗口列表 | `auto.GetRootControl().GetChildren()` | 不支持 |
| 判断控件状态 | `.IsEnabled`, `.IsOffscreen` | 不支持 |
| 操作后台窗口 | 部分支持 | 不支持（需前台） |
| 输入中文 | `.SendKeys()` 支持 | 需剪贴板中转 |
| 截图 | 需另外实现 | `pyautogui.screenshot()` |
| 图像识别 | 不支持 | `locateOnScreen()` |

### 4.3 在 AI Skill 场景中的对比

| 维度 | UIAutomationClient | PyAutoGUI |
|------|-------------------|-----------|
| **可靠性** | 高 — 不依赖屏幕坐标 | 低 — 分辨率/位置变化就失败 |
| **调试难度** | 需理解控件树结构 | 直观 — 看到坐标就知道在哪 |
| **编写速度** | 慢 — 需先用工具探查控件属性 | 快 — 坐标/截图即用 |
| **适用应用** | Win32/WPF/WinForms/Qt 等 | 任何有 GUI 的程序 |
| **不适用** | 游戏、DirectX、无障碍支持差的应用 | 需要高精度的自动化测试 |
| **中文支持** | 原生支持 | 需剪贴板中转 |
| **AI 生成代码** | AI 需知道控件属性才能写 | AI 只需知道坐标即可写 |

## 五、选择建议

```
需要操作 Windows 桌面应用？
├─ 是 → 需要读取控件内容（文本、状态）？
│       ├─ 是 → UIAutomationClient
│       └─ 否 → 只需点击/输入？
│               ├─ 知道控件名称 → UIAutomationClient
│               └─ 只知道屏幕位置 → PyAutoGUI
└─ 否 → 需要跨平台？
        ├─ 是 → PyAutoGUI
        └─ 否 → 看应用类型决定
```

**AI Skill 中的推荐**：
- **首选 UIAutomationClient**：可靠性高，可读取控件内容验证结果，不受窗口位置影响
- **PyAutoGUI 作为补充**：用于 UIAutomationClient 无法覆盖的场景（图像识别、特殊应用）
- **两者可组合使用**：UIAutomationClient 定位控件 + PyAutoGUI 截图验证

## 六、注意事项

### UIAutomationClient 注意
1. 部分应用（DirectX 游戏、某些 Electron 应用）控件树不完整
2. `searchDepth` 参数控制搜索深度，设太大会慢
3. 用 `.Exists(timeout)` 等待控件出现，不要用 `time.sleep`
4. `SendKeys` 使用特殊的按键语法：`{Enter}`, `{Ctrl}a{/Ctrl}`

### PyAutoGUI 注意
1. `FAILSAFE = True` 必须保持，紧急时鼠标移到左上角中止
2. 操作间隔 `PAUSE` 不要设为 0，避免系统来不及处理
3. DPI 缩放下坐标可能不对，用 `pyautogui.size()` 检查实际分辨率
4. 图像识别需要 `opencv-python` 支持 `confidence` 参数

Sources:
- [yinkaisheng/Python-UIAutomation-for-Windows](https://github.com/yinkaisheng/Python-UIAutomation-for-Windows)
- [Microsoft UI Automation Overview](https://learn.microsoft.com/en-us/windows/win32/winauto/uiauto-uiautomationoverview)
- [PyAutoGUI Official Docs](https://pyautogui.readthedocs.io/)
- [PyAutoGUI vs Pywinauto — Reddit](https://www.reddit.com/r/Python/comments/8bymeo/pyautogui_vs_pywinauto/)
- [Pavel Yosifovich — The Power of UI Automation (2024)](https://scorpiosoftware.net/2024/03/26/the-power-of-ui-automation/)
