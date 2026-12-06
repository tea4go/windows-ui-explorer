# -*- coding: utf-8 -*-
"""Windows UI 测试工具 — 通过 uiautomation + pyautogui 操作和验证 UI。

提供 CLI 子命令用于：查找控件、点击、读取文本、输入、截图、图像识别点击、热键、等待、
窗口管理、滚动、拖拽、分类元素提取、按名称点击、原始坐标点击、鼠标移动、查找文本、OCR。

用法:
  python ui_tester.py list [--filter KEYWORD]
  python ui_tester.py find --class CLASS [--name NAME] [--type TYPE] [--auto-id ID] [--depth N]
  python ui_tester.py click --class CLASS [--name NAME] [--type TYPE] [--auto-id ID] [--right] [--double]
  python ui_tester.py read --class CLASS [--name NAME] [--type TYPE] [--auto-id ID] [--value]
  python ui_tester.py type --class CLASS --text TEXT [--name NAME] [--type TYPE] [--clipboard]
  python ui_tester.py screenshot [--class CLASS] [-o FILE] [--region X,Y,W,H] [--base64]
  python ui_tester.py imgclick IMAGE [--confidence 0.9] [--timeout 10]
  python ui_tester.py hotkey KEY [KEY ...]
  python ui_tester.py wait [--class CLASS] [--name NAME] [--image IMG] [--text TEXT]
                          [--window-title TITLE] [--seconds N] [--timeout N]
  python ui_tester.py window (--class CLASS | --title TITLE | --active) [--focus] [--minimize] [--maximize] [--close]
  python ui_tester.py scroll (up|down) AMOUNT
  python ui_tester.py drag X1 Y1 X2 Y2 [--duration SEC]
  python ui_tester.py elements --class CLASS [--buttons] [--links] [--json]
  python ui_tester.py readtext --class CLASS
  python ui_tester.py clickname "元素名" [--class CLASS] [--exact] [--list] [--delay SEC]
  python ui_tester.py clickcoord X Y [--button left|right|middle] [--clicks N]
  python ui_tester.py mousemove X Y [--duration SEC]
  python ui_tester.py typetext TEXT
  python ui_tester.py findtext "搜索文本" [--class CLASS]
  python ui_tester.py readocr X Y W H

示例:
  python ui_tester.py list
  python ui_tester.py list --filter notepad
  python ui_tester.py find --class Notepad
  python ui_tester.py click --class Notepad --name "文件"
  python ui_tester.py type --class Notepad --type Edit --text "Hello"
  python ui_tester.py screenshot --class Notepad -o notepad.png
  python ui_tester.py screenshot --base64
  python ui_tester.py hotkey ctrl alt shift k
  python ui_tester.py window --active
  python ui_tester.py window --title "Notepad" --focus
  python ui_tester.py window --title "Calculator" --close
  python ui_tester.py scroll down 5
  python ui_tester.py drag 100 100 500 300
  python ui_tester.py elements --class Notepad --buttons
  python ui_tester.py readtext --class Notepad
  python ui_tester.py clickname "OK" --class Notepad
  python ui_tester.py clickname --list --class Chrome
  python ui_tester.py clickname "Save" --delay 2
  python ui_tester.py clickcoord 500 300
  python ui_tester.py clickcoord 500 300 --button right --clicks 2
  python ui_tester.py mousemove 500 300
  python ui_tester.py typetext "Hello World"
  python ui_tester.py findtext "Login" --class Chrome
  python ui_tester.py wait --text "Ready" --class MyApp
  python ui_tester.py wait --window-title "Notepad"
  python ui_tester.py readocr 100 200 300 400
"""
import sys
import os
import time
import argparse
import json

sys.stdout.reconfigure(encoding='utf-8')


# ============ 通用工具 ============

def _output(data, json_mode=False):
    """统一输出，支持纯文本和 JSON"""
    if json_mode:
        print(json.dumps(data, ensure_ascii=False, indent=2))
    elif isinstance(data, dict):
        for k, v in data.items():
            print(f'{k}: {v}')
    elif isinstance(data, list):
        for item in data:
            if isinstance(item, dict):
                print('---')
                for k, v in item.items():
                    print(f'  {k}: {v}')
            else:
                print(item)
    else:
        print(data)


def _find_window(class_name, name=None, timeout=3):
    """查找窗口控件（uiautomation）"""
    import uiautomation as auto
    kwargs = {'searchDepth': 1}
    if class_name:
        kwargs['ClassName'] = class_name
    if name:
        kwargs['Name'] = name
    win = auto.WindowControl(**kwargs)
    if win.Exists(timeout):
        return win
    return None


def _find_control(window, name=None, ctrl_type=None, auto_id=None, depth=8):
    """在窗口内查找子控件"""
    if not any([name, ctrl_type, auto_id]):
        return window

    type_map = {
        'Button': 'ButtonControl',
        'Edit': 'EditControl',
        'Text': 'TextControl',
        'Menu': 'MenuControl',
        'MenuItem': 'MenuItemControl',
        'MenuBar': 'MenuBarControl',
        'ComboBox': 'ComboBoxControl',
        'CheckBox': 'CheckBoxControl',
        'RadioButton': 'RadioButtonControl',
        'List': 'ListControl',
        'ListItem': 'ListItemControl',
        'Tab': 'TabControl',
        'TabItem': 'TabItemControl',
        'Tree': 'TreeControl',
        'TreeItem': 'TreeItemControl',
        'Pane': 'PaneControl',
        'Group': 'GroupControl',
        'StatusBar': 'StatusBarControl',
        'ToolBar': 'ToolBarControl',
        'ProgressBar': 'ProgressBarControl',
        'Slider': 'SliderControl',
        'Spinner': 'SpinnerControl',
        'Hyperlink': 'HyperlinkControl',
        'Image': 'ImageControl',
        'Table': 'TableControl',
        'DataItem': 'DataItemControl',
        'Document': 'DocumentControl',
        'Header': 'HeaderControl',
        'TitleBar': 'TitleBarControl',
        'Window': 'WindowControl',
    }

    kwargs = {'searchDepth': depth}
    if name:
        kwargs['Name'] = name
    if auto_id:
        kwargs['AutomationId'] = auto_id

    if ctrl_type:
        full_type = type_map.get(ctrl_type, ctrl_type + 'Control')
        finder = getattr(window, full_type, None)
        if finder:
            return finder(**kwargs)

    return window.FindControl(kwargs.get('Name'), **kwargs)


def _control_info(ctrl):
    """提取控件关键属性"""
    info = {
        'type': getattr(ctrl, 'ControlTypeName', ''),
        'name': '',
        'class': '',
        'auto_id': '',
        'rect': '',
        'enabled': '',
        'value': '',
    }
    try:
        info['name'] = ctrl.Name or ''
    except Exception:
        pass
    try:
        info['class'] = ctrl.ClassName or ''
    except Exception:
        pass
    try:
        info['auto_id'] = ctrl.AutomationId or ''
    except Exception:
        pass
    try:
        r = ctrl.BoundingRectangle
        info['rect'] = f'({r.left},{r.top},{r.right},{r.bottom})'
    except Exception:
        pass
    try:
        info['enabled'] = ctrl.IsEnabled
    except Exception:
        info['enabled'] = '?'
    try:
        vp = ctrl.GetValuePattern()
        if vp:
            info['value'] = vp.Value or ''
    except Exception:
        pass
    return info


# ============ 子命令实现 ============

def cmd_list(args):
    """列出所有顶层窗口"""
    import uiautomation as auto
    root = auto.GetRootControl()
    windows = []
    for w in root.GetChildren():
        try:
            n = w.Name or ''
            c = w.ClassName or ''
        except Exception:
            continue
        if not n and not c:
            continue
        if args.filter and args.filter.lower() not in (n.lower() + c.lower()):
            continue
        windows.append({'class': c, 'name': n})
    _output(windows, args.json)
    return len(windows)


def cmd_find(args):
    """查找控件并显示属性"""
    win = _find_window(args.wnd_class, name=args.wnd_name)
    if not win:
        print(f'未找到窗口: class={args.wnd_class}', file=sys.stderr)
        return 1

    if not any([args.name, args.type, args.auto_id]):
        info = _control_info(win)
        _output(info, args.json)
        return 0

    ctrl = _find_control(win, name=args.name, ctrl_type=args.type,
                         auto_id=args.auto_id, depth=args.depth)
    if not ctrl or not ctrl.Exists(1):
        print('未找到匹配的控件', file=sys.stderr)
        return 1

    info = _control_info(ctrl)
    _output(info, args.json)

    # 如果找到的是容器，也列出子控件
    if args.children:
        print('\n子控件:')
        for child in ctrl.GetChildren():
            ci = _control_info(child)
            print(f'  [{ci["type"]}] {ci["name"]}  class={ci["class"]}  id={ci["auto_id"]}')

    return 0


def cmd_click(args):
    """点击控件"""
    win = _find_window(args.wnd_class, name=args.wnd_name)
    if not win:
        print(f'未找到窗口: class={args.wnd_class}', file=sys.stderr)
        return 1

    ctrl = _find_control(win, name=args.name, ctrl_type=args.type,
                         auto_id=args.auto_id, depth=args.depth)
    if not ctrl or not ctrl.Exists(2):
        print('未找到匹配的控件', file=sys.stderr)
        return 1

    # 先激活窗口
    try:
        win.SetFocus()
        time.sleep(0.3)
    except Exception:
        pass

    if args.right:
        ctrl.RightClick()
        action = '右键点击'
    elif args.double:
        ctrl.DoubleClick()
        action = '双击'
    else:
        ctrl.Click()
        action = '点击'

    info = _control_info(ctrl)
    print(f'{action}: [{info["type"]}] {info["name"]}')
    return 0


def cmd_read(args):
    """读取控件文本/值"""
    win = _find_window(args.wnd_class, name=args.wnd_name)
    if not win:
        print(f'未找到窗口: class={args.wnd_class}', file=sys.stderr)
        return 1

    ctrl = _find_control(win, name=args.name, ctrl_type=args.type,
                         auto_id=args.auto_id, depth=args.depth)
    if not ctrl or not ctrl.Exists(1):
        print('未找到匹配的控件', file=sys.stderr)
        return 1

    info = _control_info(ctrl)
    print(f'名称: {info["name"]}')
    print(f'类型: {info["type"]}')
    print(f'类名: {info["class"]}')
    print(f'AutoID: {info["auto_id"]}')
    print(f'位置: {info["rect"]}')
    print(f'启用: {info["enabled"]}')
    if info["value"]:
        print(f'值: {info["value"]}')

    if args.value:
        try:
            vp = ctrl.GetValuePattern()
            if vp:
                print(f'Value Pattern: {vp.Value}')
        except Exception:
            pass

    return 0


def cmd_type(args):
    """向控件输入文本"""
    win = _find_window(args.wnd_class, name=args.wnd_name)
    if not win:
        print(f'未找到窗口: class={args.wnd_class}', file=sys.stderr)
        return 1

    ctrl = _find_control(win, name=args.name, ctrl_type=args.type,
                         auto_id=args.auto_id, depth=args.depth)
    if not ctrl or not ctrl.Exists(2):
        print('未找到匹配的控件', file=sys.stderr)
        return 1

    # 激活窗口并聚焦控件
    try:
        win.SetFocus()
        time.sleep(0.3)
        ctrl.Click()
        time.sleep(0.2)
    except Exception:
        pass

    if args.clipboard:
        import pyperclip
        pyperclip.copy(args.text)
        import pyautogui
        pyautogui.hotkey('ctrl', 'v')
        print(f'已通过剪贴板输入: {args.text}')
    else:
        try:
            ctrl.SendKeys(args.text)
            print(f'已输入: {args.text}')
        except Exception as e:
            # SendKeys 不支持中文，自动切换剪贴板
            if any('\u4e00' <= c <= '\u9fff' for c in args.text):
                print('检测到中文，自动切换剪贴板输入')
                import pyperclip
                pyperclip.copy(args.text)
                import pyautogui
                pyautogui.hotkey('ctrl', 'v')
                print(f'已输入: {args.text}')
            else:
                raise

    return 0


def cmd_screenshot(args):
    """截取窗口或全屏截图"""
    import pyautogui
    import base64

    output = args.output or 'screenshot.png'

    if args.region:
        parts = [int(x) for x in args.region.split(',')]
        if len(parts) == 4:
            x, y, w, h = parts
            img = pyautogui.screenshot(region=(x, y, w, h))
        else:
            print('--region 格式: X,Y,W,H', file=sys.stderr)
            return 1
    elif args.wnd_class:
        win = _find_window(args.wnd_class, name=args.wnd_name)
        if not win:
            print(f'未找到窗口: class={args.wnd_class}', file=sys.stderr)
            return 1
        try:
            r = win.BoundingRectangle
            if r.right > r.left and r.bottom > r.top:
                img = pyautogui.screenshot(region=(r.left, r.top, r.right - r.left, r.bottom - r.top))
            else:
                print('窗口位置无效', file=sys.stderr)
                return 1
        except Exception as e:
            print(f'截图失败: {e}', file=sys.stderr)
            return 1
    else:
        img = pyautogui.screenshot()

    if args.base64:
        import io
        buf = io.BytesIO()
        img.save(buf, format='PNG')
        b64 = base64.b64encode(buf.getvalue()).decode('ascii')
        print(b64)
    else:
        img.save(output)
        print(f'截图已保存: {output}')

    return 0


def cmd_imgclick(args):
    """图像识别点击"""
    import pyautogui

    confidence = args.confidence
    timeout = args.timeout
    start = time.time()

    while time.time() - start < timeout:
        try:
            pos = pyautogui.locateOnScreen(args.image, confidence=confidence)
        except Exception:
            pos = None
        if pos:
            center = pyautogui.center(pos)
            if args.right:
                pyautogui.rightClick(center.x, center.y)
                print(f'右键点击图像: {args.image} at ({center.x}, {center.y})')
            elif args.double:
                pyautogui.doubleClick(center.x, center.y)
                print(f'双击图像: {args.image} at ({center.x}, {center.y})')
            else:
                pyautogui.click(center.x, center.y)
                print(f'点击图像: {args.image} at ({center.x}, {center.y})')
            return 0
        time.sleep(0.5)

    print(f'超时未找到图像: {args.image} ({timeout}秒)', file=sys.stderr)
    return 1


def cmd_hotkey(args):
    """发送组合键"""
    import pyautogui

    keys = args.keys
    if len(keys) == 1:
        pyautogui.press(keys[0])
        print(f'按键: {keys[0]}')
    else:
        pyautogui.hotkey(*keys)
        print(f'组合键: {"+".join(keys)}')
    return 0


def cmd_wait(args):
    """等待控件、图像、文本或窗口出现"""
    if args.seconds:
        time.sleep(args.seconds)
        print(f'等待 {args.seconds} 秒完成')
        return 0

    timeout = args.timeout or 10
    start = time.time()

    if args.image:
        import pyautogui
        while time.time() - start < timeout:
            try:
                pos = pyautogui.locateOnScreen(args.image, confidence=args.confidence or 0.9)
            except Exception:
                pos = None
            if pos:
                center = pyautogui.center(pos)
                print(f'图像出现: {args.image} at ({center.x}, {center.y})')
                return 0
            time.sleep(0.5)
        print(f'等待图像超时: {args.image} ({timeout}秒)', file=sys.stderr)
        return 1

    elif getattr(args, 'window_title', ''):
        # 等待窗口出现（按标题部分匹配）
        import uiautomation as auto
        target = args.window_title.lower()
        while time.time() - start < timeout:
            root = auto.GetRootControl()
            for w in root.GetChildren():
                try:
                    name = w.Name or ''
                except Exception:
                    continue
                if target in name.lower():
                    elapsed = time.time() - start
                    print(f'窗口已出现: {name} ({elapsed:.1f}秒)')
                    return 0
            time.sleep(0.5)
        print(f'等待窗口超时: {args.window_title} ({timeout}秒)', file=sys.stderr)
        return 1

    elif getattr(args, 'text', ''):
        # 等待文本出现（在指定窗口或所有窗口中搜索）
        import uiautomation as auto
        search_text = args.text.lower()

        if args.wnd_class:
            win = _find_window(args.wnd_class, timeout=0)
            if not win:
                print(f'未找到窗口: class={args.wnd_class}', file=sys.stderr)
                return 1
            windows = [win]
        else:
            root = auto.GetRootControl()
            windows = [w for w in root.GetChildren() if w.Name][:5]

        while time.time() - start < timeout:
            for w in windows:
                results = []
                _search_text_in_ctrl(w, search_text, results, '', depth=0, max_depth=12)
                if results:
                    elapsed = time.time() - start
                    print(f'文本已出现: {results[0]["name"]} ({elapsed:.1f}秒)')
                    return 0
            time.sleep(0.5)
        print(f'等待文本超时: {args.text} ({timeout}秒)', file=sys.stderr)
        return 1

    elif args.wnd_class or args.name:
        import uiautomation as auto
        win = _find_window(args.wnd_class, name=args.wnd_name, timeout=0)
        if not win:
            print(f'未找到窗口: class={args.wnd_class}', file=sys.stderr)
            return 1

        while time.time() - start < timeout:
            ctrl = _find_control(win, name=args.name, ctrl_type=args.type,
                                 auto_id=args.auto_id, depth=args.depth)
            if ctrl and ctrl.Exists(0):
                print(f'控件已出现: [{ctrl.ControlTypeName}] {ctrl.Name}')
                return 0
            time.sleep(0.5)

        print(f'等待控件超时 ({timeout}秒)', file=sys.stderr)
        return 1

    else:
        print('请指定 --seconds, --image, --text, --window-title 或 --class/--name', file=sys.stderr)
        return 1


# ============ 新增子命令实现 ============

def cmd_window(args):
    """窗口管理操作"""
    import uiautomation as auto

    if args.active:
        # 获取当前活跃窗口
        root = auto.GetRootControl()
        for w in root.GetChildren():
            try:
                if hasattr(w, 'IsTopmost') and w.IsTopmost:
                    info = _control_info(w)
                    print(f'当前活跃窗口: [{info["class"]}] {info["name"]}')
                    return 0
            except Exception:
                pass
        # 备用：遍历找有焦点标记的窗口
        for w in root.GetChildren():
            try:
                r = w.BoundingRectangle
                if r.left >= 0 and r.top >= 0 and (r.right - r.left) > 100:
                    info = _control_info(w)
                    if info['name']:
                        print(f'当前活跃窗口: [{info["class"]}] {info["name"]}')
                        return 0
            except Exception:
                pass
        print('未检测到活跃窗口', file=sys.stderr)
        return 1

    # 按标题或类名查找窗口
    win = None
    if args.wnd_class:
        win = _find_window(args.wnd_class, timeout=2)
    elif args.wnd_title:
        win = _find_window(None, name=args.wnd_title, timeout=2)
    else:
        print('请指定 --class 或 --title 或 --active', file=sys.stderr)
        return 1

    if not win:
        target = args.wnd_class or args.wnd_title
        print(f'未找到窗口: {target}', file=sys.stderr)
        return 1

    info = _control_info(win)
    action_done = False

    if args.focus:
        try:
            win.SetFocus()
            print(f'已聚焦: [{info["class"]}] {info["name"]}')
            action_done = True
        except Exception as e:
            print(f'聚焦失败: {e}', file=sys.stderr)
            return 1

    if args.minimize:
        try:
            win.Minimize()
            print(f'已最小化: [{info["class"]}] {info["name"]}')
            action_done = True
        except Exception as e:
            print(f'最小化失败: {e}', file=sys.stderr)
            return 1

    if args.maximize:
        try:
            win.Maximize()
            print(f'已最大化: [{info["class"]}] {info["name"]}')
            action_done = True
        except Exception as e:
            print(f'最大化失败: {e}', file=sys.stderr)
            return 1

    if args.close:
        try:
            win.Close()
            print(f'已关闭: [{info["class"]}] {info["name"]}')
            action_done = True
        except Exception as e:
            print(f'关闭失败: {e}', file=sys.stderr)
            return 1

    if not action_done:
        # 无操作参数时显示窗口信息
        _output(info, getattr(args, 'json', False))

    return 0


def cmd_scroll(args):
    """滚动操作"""
    import pyautogui

    direction = args.direction
    amount = args.amount

    try:
        if direction == 'up':
            pyautogui.scroll(amount * 120)
        elif direction == 'down':
            pyautogui.scroll(-amount * 120)
        else:
            print('方向必须是 up 或 down', file=sys.stderr)
            return 1
        print(f'已滚动 {direction} {amount} 格')
        return 0
    except Exception as e:
        print(f'滚动失败: {e}', file=sys.stderr)
        return 1


def cmd_drag(args):
    """拖拽操作"""
    import pyautogui

    duration = args.duration
    try:
        pyautogui.moveTo(args.x1, args.y1)
        pyautogui.drag(args.x2 - args.x1, args.y2 - args.y1, duration=duration, button='left')
        print(f'已拖拽: ({args.x1},{args.y1}) -> ({args.x2},{args.y2})')
        return 0
    except Exception as e:
        print(f'拖拽失败: {e}', file=sys.stderr)
        return 1


def cmd_elements(args):
    """分类提取窗口内的交互UI元素"""
    import uiautomation as auto

    win = _find_window(args.wnd_class, name=args.wnd_name, timeout=3)
    if not win:
        print(f'未找到窗口: class={args.wnd_class}', file=sys.stderr)
        return 1

    # 元素分类
    categories = {
        'buttons': [],
        'links': [],
        'menu_items': [],
        'tabs': [],
        'checkboxes': [],
        'radio_buttons': [],
        'text_fields': [],
        'dropdowns': [],
        'list_items': [],
        'other': [],
    }

    type_mapping = {
        'ButtonControl': 'buttons',
        'HyperlinkControl': 'links',
        'MenuItemControl': 'menu_items',
        'TabItemControl': 'tabs',
        'CheckBoxControl': 'checkboxes',
        'RadioButtonControl': 'radio_buttons',
        'EditControl': 'text_fields',
        'ComboBoxControl': 'dropdowns',
        'ListItemControl': 'list_items',
    }

    try:
        for ctrl in win.GetChildren():
            _collect_elements_recursive(ctrl, categories, type_mapping, depth=0, max_depth=10)
    except Exception as e:
        print(f'遍历控件失败: {e}', file=sys.stderr)

    # 按过滤参数输出
    if args.buttons:
        categories = {'buttons': categories.get('buttons', [])}
    elif args.links:
        categories = {'links': categories.get('links', [])}

    # 移除空分类
    categories = {k: v for k, v in categories.items() if v}

    if args.json:
        print(json.dumps(categories, ensure_ascii=False, indent=2))
    else:
        win_name = ''
        try:
            win_name = win.Name or ''
        except Exception:
            pass
        print(f'窗口: {win_name}\n')
        for cat, items in categories.items():
            if items:
                print(f'=== {cat.upper()} ({len(items)}) ===')
                for item in items:
                    coords = f' @ ({item["cx"]},{item["cy"]})' if item.get('cx') else ''
                    enabled = '' if item.get('enabled', True) else ' [禁用]'
                    print(f'  [{item["type"]}] {item["name"]}{coords}{enabled}')
                print()

    return 0


def _collect_elements_recursive(ctrl, categories, type_mapping, depth, max_depth):
    """递归收集UI元素"""
    if depth > max_depth:
        return
    try:
        ctrl_type = ctrl.ControlTypeName
        name = ''
        try:
            name = ctrl.Name or ''
        except Exception:
            pass

        if not name and ctrl_type not in ('EditControl', 'DocumentControl'):
            pass  # 跳过无名非编辑控件，但仍遍历子控件
        else:
            cat_key = type_mapping.get(ctrl_type, '')
            if cat_key:
                elem = {
                    'name': name,
                    'type': ctrl_type.replace('Control', ''),
                    'enabled': True,
                }
                try:
                    elem['enabled'] = ctrl.IsEnabled
                except Exception:
                    pass
                try:
                    r = ctrl.BoundingRectangle
                    elem['cx'] = (r.left + r.right) // 2
                    elem['cy'] = (r.top + r.bottom) // 2
                    elem['rect'] = f'({r.left},{r.top},{r.right},{r.bottom})'
                except Exception:
                    pass
                if name or ctrl_type in ('EditControl', 'DocumentControl'):
                    categories[cat_key].append(elem)
            elif name:
                elem = {
                    'name': name,
                    'type': ctrl_type.replace('Control', ''),
                    'enabled': True,
                }
                try:
                    elem['enabled'] = ctrl.IsEnabled
                except Exception:
                    pass
                try:
                    r = ctrl.BoundingRectangle
                    elem['cx'] = (r.left + r.right) // 2
                    elem['cy'] = (r.top + r.bottom) // 2
                except Exception:
                    pass
                categories['other'].append(elem)

        # 递归子控件
        for child in ctrl.GetChildren():
            _collect_elements_recursive(child, categories, type_mapping, depth + 1, max_depth)
    except Exception:
        pass


def cmd_readtext(args):
    """读取窗口内全部文本"""
    import uiautomation as auto

    win = _find_window(args.wnd_class, name=args.wnd_name, timeout=3)
    if not win:
        print(f'未找到窗口: class={args.wnd_class}', file=sys.stderr)
        return 1

    texts = []

    def _collect_texts(ctrl, depth=0):
        if depth > 15:
            return
        try:
            name = ctrl.Name
            if name and name.strip():
                texts.append(name.strip())
        except Exception:
            pass
        try:
            vp = ctrl.GetValuePattern()
            if vp and vp.Value and vp.Value.strip():
                texts.append(vp.Value.strip())
        except Exception:
            pass
        try:
            for child in ctrl.GetChildren():
                _collect_texts(child, depth + 1)
        except Exception:
            pass

    _collect_texts(win)

    # 去重保持顺序
    seen = set()
    unique = []
    for t in texts:
        if t not in seen:
            seen.add(t)
            unique.append(t)

    if unique:
        print('\n'.join(unique))
    else:
        win_name = ''
        try:
            win_name = win.Name or ''
        except Exception:
            pass
        print(f'窗口 {win_name} 内未找到文本', file=sys.stderr)

    return 0


def cmd_clickname(args):
    """按名称点击UI元素（无需坐标）"""
    import uiautomation as auto

    CLICKABLE_TYPES = {
        'ButtonControl', 'HyperlinkControl', 'MenuItemControl', 'TabItemControl',
        'ListItemControl', 'CheckBoxControl', 'RadioButtonControl', 'TreeItemControl',
    }

    if args.list:
        # 枚举可点击元素
        if args.wnd_class:
            win = _find_window(args.wnd_class, name=args.wnd_name, timeout=3)
            if not win:
                print(f'未找到窗口: class={args.wnd_class}', file=sys.stderr)
                return 1
            windows = [win]
        else:
            root = auto.GetRootControl()
            windows = [w for w in root.GetChildren() if w.Name][:5]

        elements = []
        for w in windows:
            win_name = ''
            try:
                win_name = w.Name or ''
            except Exception:
                pass
            _collect_clickable(w, elements, CLICKABLE_TYPES, win_name, depth=0, max_depth=10)

        if not elements:
            print('未找到可点击元素')
        else:
            print(f'找到 {len(elements)} 个可点击元素:\n')
            current_win = None
            for elem in elements:
                if elem['window'] != current_win:
                    current_win = elem['window']
                    print(f'\n=== {current_win} ===')
                coords = f' @ ({elem["cx"]},{elem["cy"]})' if elem.get('cx') else ''
                print(f'  [{elem["type"]}] {elem["name"]}{coords}')
        return 0

    if not args.element:
        print('请指定元素名称或使用 --list 枚举', file=sys.stderr)
        return 1

    # 查找并点击
    element_name = args.element.lower()
    candidates = []

    if args.wnd_class:
        win = _find_window(args.wnd_class, name=args.wnd_name, timeout=3)
        if not win:
            print(f'未找到窗口: class={args.wnd_class}', file=sys.stderr)
            return 1
        windows = [win]
    else:
        root = auto.GetRootControl()
        windows = [w for w in root.GetChildren() if w.Name]

    for w in windows:
        win_name = ''
        try:
            win_name = w.Name or ''
        except Exception:
            pass
        _find_clickable_candidates(w, candidates, element_name, CLICKABLE_TYPES,
                                   args.type_filter, args.exact, win_name,
                                   depth=0, max_depth=10)

    if not candidates:
        print(f'未找到元素: {args.element}', file=sys.stderr)
        return 1

    # 优先精确匹配
    exact_matches = [c for c in candidates if c['name'].lower() == element_name]
    if exact_matches:
        candidates = exact_matches

    target = candidates[0]

    # 点击前延迟
    if getattr(args, 'delay', 0) > 0:
        time.sleep(args.delay)

    try:
        target['ctrl'].Click()
        print(f'已点击 [{target["type"]}] {target["name"]} in {target["window"]}')
        return 0
    except Exception as e:
        print(f'点击失败: {e}', file=sys.stderr)
        return 1


def _collect_clickable(ctrl, elements, clickable_types, win_name, depth, max_depth):
    """递归收集可点击元素"""
    if depth > max_depth:
        return
    try:
        ctrl_type = ctrl.ControlTypeName
        name = ''
        try:
            name = ctrl.Name or ''
        except Exception:
            pass

        if ctrl_type in clickable_types and name:
            elem = {'name': name, 'type': ctrl_type.replace('Control', ''), 'window': win_name}
            try:
                if ctrl.IsEnabled:
                    r = ctrl.BoundingRectangle
                    elem['cx'] = (r.left + r.right) // 2
                    elem['cy'] = (r.top + r.bottom) // 2
                    elements.append(elem)
            except Exception:
                pass

        for child in ctrl.GetChildren():
            _collect_clickable(child, elements, clickable_types, win_name, depth + 1, max_depth)
    except Exception:
        pass


def _find_clickable_candidates(ctrl, candidates, name_lower, clickable_types,
                                type_filter, exact, win_name, depth, max_depth):
    """递归查找匹配的可点击元素"""
    if depth > max_depth:
        return
    try:
        ctrl_type = ctrl.ControlTypeName
        name = ''
        try:
            name = ctrl.Name or ''
        except Exception:
            pass

        if ctrl_type in clickable_types and name:
            # 类型过滤
            if type_filter and ctrl_type.replace('Control', '').lower() != type_filter.lower():
                pass
            else:
                # 名称匹配
                if exact:
                    match = name.lower() == name_lower
                else:
                    match = name_lower in name.lower()

                if match:
                    try:
                        if ctrl.IsEnabled:
                            r = ctrl.BoundingRectangle
                            candidates.append({
                                'ctrl': ctrl,
                                'name': name,
                                'type': ctrl_type.replace('Control', ''),
                                'window': win_name,
                                'cx': (r.left + r.right) // 2,
                                'cy': (r.top + r.bottom) // 2,
                            })
                    except Exception:
                        pass

        for child in ctrl.GetChildren():
            _find_clickable_candidates(child, candidates, name_lower, clickable_types,
                                        type_filter, exact, win_name, depth + 1, max_depth)
    except Exception:
        pass


def cmd_clickcoord(args):
    """在原始坐标点击（不依赖 UI Automation）"""
    import pyautogui

    button = args.button
    clicks = args.clicks

    try:
        pyautogui.click(x=args.x, y=args.y, button=button, clicks=clicks)
        print(f'已点击 ({args.x}, {args.y}) button={button} clicks={clicks}')
        return 0
    except Exception as e:
        print(f'点击失败: {e}', file=sys.stderr)
        return 1


def cmd_mousemove(args):
    """移动鼠标到指定坐标（不点击）"""
    import pyautogui

    duration = args.duration
    try:
        pyautogui.moveTo(args.x, args.y, duration=duration)
        print(f'已移动鼠标到 ({args.x}, {args.y})')
        return 0
    except Exception as e:
        print(f'移动失败: {e}', file=sys.stderr)
        return 1


def cmd_typetext(args):
    """在当前光标位置输入文本"""
    import pyautogui
    import pyperclip

    text = args.text

    # 检测是否包含中文或非ASCII字符
    if any(ord(c) > 127 for c in text):
        pyperclip.copy(text)
        time.sleep(0.1)
        pyautogui.hotkey('ctrl', 'v')
        print(f'已通过剪贴板输入: {text}')
    else:
        interval = args.interval
        pyautogui.write(text, interval=interval)
        print(f'已输入: {text}')
    return 0


def cmd_findtext(args):
    """搜索文本并返回坐标（不点击）"""
    import uiautomation as auto

    search_text = args.text.lower()

    if args.wnd_class:
        win = _find_window(args.wnd_class, timeout=3)
        if not win:
            print(f'未找到窗口: class={args.wnd_class}', file=sys.stderr)
            return 1
        windows = [win]
    else:
        root = auto.GetRootControl()
        windows = [w for w in root.GetChildren() if w.Name][:5]

    results = []
    for w in windows:
        win_name = ''
        try:
            win_name = w.Name or ''
        except Exception:
            pass
        _search_text_in_ctrl(w, search_text, results, win_name, depth=0, max_depth=12)

    if not results:
        print(f'未找到文本: {args.text}', file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(results, ensure_ascii=False, indent=2))
    else:
        for r in results:
            coords = f' @ ({r["cx"]},{r["cy"]})' if r.get('cx') else ''
            rect = f' rect=({r["rect"]})' if r.get('rect') else ''
            print(f'{r["name"]}{coords}{rect}  [window: {r["window"]}]')

    return 0


def _search_text_in_ctrl(ctrl, search_lower, results, win_name, depth, max_depth):
    """递归搜索文本"""
    if depth > max_depth:
        return
    try:
        name = ''
        try:
            name = ctrl.Name or ''
        except Exception:
            pass

        if name and search_lower in name.lower():
            info = {'name': name, 'window': win_name}
            try:
                r = ctrl.BoundingRectangle
                info['cx'] = (r.left + r.right) // 2
                info['cy'] = (r.top + r.bottom) // 2
                info['rect'] = f'{r.left},{r.top},{r.right},{r.bottom}'
            except Exception:
                pass
            results.append(info)

        for child in ctrl.GetChildren():
            _search_text_in_ctrl(child, search_lower, results, win_name, depth + 1, max_depth)
    except Exception:
        pass


def cmd_readocr(args):
    """OCR 读取屏幕区域文本"""
    import pyautogui

    try:
        import pytesseract
        from PIL import Image
        has_tesseract = True
    except ImportError:
        has_tesseract = False

    if not has_tesseract:
        # 纯 pyautogui 截图 + 基本提示
        print('OCR 需要安装 pytesseract 和 Tesseract OCR 引擎', file=sys.stderr)
        print('安装方法:', file=sys.stderr)
        print('  pip install pytesseract', file=sys.stderr)
        print('  下载 Tesseract: https://github.com/UB-Mannheim/tesseract/wiki', file=sys.stderr)
        print('', file=sys.stderr)
        print('替代方案: 使用 readtext 或 screenshot 获取文本', file=sys.stderr)
        return 1

    x, y, w, h = args.x, args.y, args.w, args.h
    img = pyautogui.screenshot(region=(x, y, w, h))

    try:
        text = pytesseract.image_to_string(img, lang=args.lang)
        print(text.strip() if text.strip() else '(未识别到文本)')
        return 0
    except Exception as e:
        print(f'OCR 失败: {e}', file=sys.stderr)
        return 1


# ============ 主入口 ============

def main():
    parser = argparse.ArgumentParser(
        description='Windows UI 测试工具 (uiautomation + pyautogui)',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__)
    sub = parser.add_subparsers(dest='command')

    # ---- list ----
    p_list = sub.add_parser('list', help='列出所有顶层窗口')
    p_list.add_argument('--filter', default='', help='按关键字过滤窗口')
    p_list.add_argument('--json', action='store_true', help='JSON 格式输出')

    # ---- find ----
    p_find = sub.add_parser('find', help='查找控件')
    p_find.add_argument('--class', dest='wnd_class', required=True, help='窗口类名')
    p_find.add_argument('--wnd-name', dest='wnd_name', default='', help='窗口标题')
    p_find.add_argument('--name', default='', help='控件名称')
    p_find.add_argument('--type', default='', help='控件类型 (Button/Edit/Text/...)')
    p_find.add_argument('--auto-id', default='', help='自动化 ID')
    p_find.add_argument('--depth', type=int, default=8, help='搜索深度 (默认8)')
    p_find.add_argument('--children', action='store_true', help='同时列出子控件')
    p_find.add_argument('--json', action='store_true', help='JSON 格式输出')

    # ---- click ----
    p_click = sub.add_parser('click', help='点击控件')
    p_click.add_argument('--class', dest='wnd_class', required=True, help='窗口类名')
    p_click.add_argument('--wnd-name', dest='wnd_name', default='', help='窗口标题')
    p_click.add_argument('--name', default='', help='控件名称')
    p_click.add_argument('--type', default='', help='控件类型')
    p_click.add_argument('--auto-id', default='', help='自动化 ID')
    p_click.add_argument('--depth', type=int, default=8, help='搜索深度')
    p_click.add_argument('--right', action='store_true', help='右键点击')
    p_click.add_argument('--double', action='store_true', help='双击')

    # ---- read ----
    p_read = sub.add_parser('read', help='读取控件属性')
    p_read.add_argument('--class', dest='wnd_class', required=True, help='窗口类名')
    p_read.add_argument('--wnd-name', dest='wnd_name', default='', help='窗口标题')
    p_read.add_argument('--name', default='', help='控件名称')
    p_read.add_argument('--type', default='', help='控件类型')
    p_read.add_argument('--auto-id', default='', help='自动化 ID')
    p_read.add_argument('--depth', type=int, default=8, help='搜索深度')
    p_read.add_argument('--value', action='store_true', help='读取 Value Pattern 值')

    # ---- type ----
    p_type = sub.add_parser('type', help='输入文本')
    p_type.add_argument('--class', dest='wnd_class', required=True, help='窗口类名')
    p_type.add_argument('--wnd-name', dest='wnd_name', default='', help='窗口标题')
    p_type.add_argument('--name', default='', help='控件名称')
    p_type.add_argument('--type', default='', help='控件类型')
    p_type.add_argument('--auto-id', default='', help='自动化 ID')
    p_type.add_argument('--depth', type=int, default=8, help='搜索深度')
    p_type.add_argument('--text', required=True, help='要输入的文本')
    p_type.add_argument('--clipboard', action='store_true', help='通过剪贴板输入（支持中文）')

    # ---- screenshot ----
    p_ss = sub.add_parser('screenshot', help='截图')
    p_ss.add_argument('--class', dest='wnd_class', default='', help='窗口类名（不指定则全屏）')
    p_ss.add_argument('--wnd-name', dest='wnd_name', default='', help='窗口标题')
    p_ss.add_argument('-o', '--output', default='', help='输出文件名 (默认 screenshot.png)')
    p_ss.add_argument('--region', default='', help='区域截图 X,Y,W,H')
    p_ss.add_argument('--base64', action='store_true', help='输出 base64 到 stdout（不保存���件）')

    # ---- imgclick ----
    p_img = sub.add_parser('imgclick', help='图像识别点击')
    p_img.add_argument('image', help='图像文件路径')
    p_img.add_argument('--confidence', type=float, default=0.9, help='匹配阈值 (默认0.9)')
    p_img.add_argument('--timeout', type=int, default=10, help='等待超时秒数 (默认10)')
    p_img.add_argument('--right', action='store_true', help='右键点击')
    p_img.add_argument('--double', action='store_true', help='双击')

    # ---- hotkey ----
    p_hk = sub.add_parser('hotkey', help='发送组合键')
    p_hk.add_argument('keys', nargs='+', help='按键序列 (ctrl alt shift enter 等)')

    # ---- wait ----
    p_wait = sub.add_parser('wait', help='等待控件或图像或文本出现')
    p_wait.add_argument('--class', dest='wnd_class', default='', help='窗口类名')
    p_wait.add_argument('--wnd-name', dest='wnd_name', default='', help='窗口标题')
    p_wait.add_argument('--name', default='', help='控件名称')
    p_wait.add_argument('--type', default='', help='控件类型')
    p_wait.add_argument('--auto-id', default='', help='自动化 ID')
    p_wait.add_argument('--depth', type=int, default=8, help='搜索深度')
    p_wait.add_argument('--image', default='', help='等待此图像出现')
    p_wait.add_argument('--confidence', type=float, default=0.9, help='图像匹配阈值')
    p_wait.add_argument('--text', default='', help='等待此文本出现在窗口中')
    p_wait.add_argument('--window-title', dest='window_title', default='', help='等待此标题的窗口出现')
    p_wait.add_argument('--seconds', type=float, default=0, help='简单等待秒数')
    p_wait.add_argument('--timeout', type=int, default=10, help='超时秒数 (默认10)')

    # ---- window (NEW) ----
    p_win = sub.add_parser('window', help='窗口管理（聚焦/最小化/最大化/关闭/当前窗口）')
    p_win.add_argument('--class', dest='wnd_class', default='', help='窗口类名')
    p_win.add_argument('--title', dest='wnd_title', default='', help='窗口标题（部分匹配）')
    p_win.add_argument('--focus', action='store_true', help='聚焦窗口')
    p_win.add_argument('--minimize', action='store_true', help='最小化窗口')
    p_win.add_argument('--maximize', action='store_true', help='最大化窗口')
    p_win.add_argument('--close', action='store_true', help='关闭窗口')
    p_win.add_argument('--active', action='store_true', help='获取当前活跃窗口标题')
    p_win.add_argument('--json', action='store_true', help='JSON 格式输出')

    # ---- scroll (NEW) ----
    p_scroll = sub.add_parser('scroll', help='滚动')
    p_scroll.add_argument('direction', choices=['up', 'down'], help='滚动方向')
    p_scroll.add_argument('amount', type=int, help='滚动格数')

    # ---- drag (NEW) ----
    p_drag = sub.add_parser('drag', help='拖拽')
    p_drag.add_argument('x1', type=int, help='起始 X')
    p_drag.add_argument('y1', type=int, help='起始 Y')
    p_drag.add_argument('x2', type=int, help='目标 X')
    p_drag.add_argument('y2', type=int, help='目标 Y')
    p_drag.add_argument('--duration', type=float, default=0.5, help='拖拽持续时间（秒）')

    # ---- elements (NEW) ----
    p_elem = sub.add_parser('elements', help='分类提取窗口内交互UI元素')
    p_elem.add_argument('--class', dest='wnd_class', default='', help='窗口类名')
    p_elem.add_argument('--wnd-name', dest='wnd_name', default='', help='窗口标题')
    p_elem.add_argument('--buttons', action='store_true', help='仅显示按钮')
    p_elem.add_argument('--links', action='store_true', help='仅显示链接')
    p_elem.add_argument('--json', action='store_true', help='JSON 格式输出')

    # ---- readtext (NEW) ----
    p_rt = sub.add_parser('readtext', help='读取窗口内全部文本')
    p_rt.add_argument('--class', dest='wnd_class', default='', help='窗口类名')
    p_rt.add_argument('--wnd-name', dest='wnd_name', default='', help='窗口标题')

    # ---- clickname (NEW) ----
    p_cn = sub.add_parser('clickname', help='按名称点击UI元素（无需坐标）')
    p_cn.add_argument('element', nargs='?', default='', help='元素名称')
    p_cn.add_argument('--class', dest='wnd_class', default='', help='窗口类名')
    p_cn.add_argument('--wnd-name', dest='wnd_name', default='', help='窗口标题')
    p_cn.add_argument('--type', dest='type_filter', default='', help='控件类型过滤 (Button/MenuItem/...)')
    p_cn.add_argument('--exact', action='store_true', help='精确名称匹配')
    p_cn.add_argument('--list', action='store_true', help='枚举所有可点击元素')
    p_cn.add_argument('--delay', type=float, default=0, help='点击前延迟（秒）')

    # ---- clickcoord (NEW) ----
    p_cc = sub.add_parser('clickcoord', help='在原始坐标点击（不依赖 UI Automation）')
    p_cc.add_argument('x', type=int, help='X ���标')
    p_cc.add_argument('y', type=int, help='Y 坐标')
    p_cc.add_argument('--button', default='left', choices=['left', 'right', 'middle'], help='鼠标按钮 (默认 left)')
    p_cc.add_argument('--clicks', type=int, default=1, help='点击次数 (默认1，2=双击，3=三击)')

    # ---- mousemove (NEW) ----
    p_mm = sub.add_parser('mousemove', help='移动鼠标到指定坐标（不点击）')
    p_mm.add_argument('x', type=int, help='X 坐标')
    p_mm.add_argument('y', type=int, help='Y 坐标')
    p_mm.add_argument('--duration', type=float, default=0.2, help='移动动画时间（秒，默认0.2）')

    # ---- typetext (NEW) ----
    p_tt = sub.add_parser('typetext', help='在当前光标位置输入文本（无需指定窗口）')
    p_tt.add_argument('text', help='要输入的文本')
    p_tt.add_argument('--interval', type=float, default=0.01, help='按键间隔（秒，默认0.01）')

    # ---- findtext (NEW) ----
    p_ft = sub.add_parser('findtext', help='搜索文本并返回坐标（不点击）')
    p_ft.add_argument('text', help='搜索文本')
    p_ft.add_argument('--class', dest='wnd_class', default='', help='窗口类名')
    p_ft.add_argument('--json', action='store_true', help='JSON 格式输出')

    # ---- readocr (NEW) ----
    p_ocr = sub.add_parser('readocr', help='OCR 读取屏幕区域文本（需 Tesseract）')
    p_ocr.add_argument('x', type=int, help='区域左上角 X')
    p_ocr.add_argument('y', type=int, help='区域左上角 Y')
    p_ocr.add_argument('w', type=int, help='区域宽度')
    p_ocr.add_argument('h', type=int, help='区域高度')
    p_ocr.add_argument('--lang', default='chi_sim+eng', help='OCR 语言（默认 chi_sim+eng）')

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return 0

    commands = {
        'list': cmd_list,
        'find': cmd_find,
        'click': cmd_click,
        'read': cmd_read,
        'type': cmd_type,
        'screenshot': cmd_screenshot,
        'imgclick': cmd_imgclick,
        'hotkey': cmd_hotkey,
        'wait': cmd_wait,
        'window': cmd_window,
        'scroll': cmd_scroll,
        'drag': cmd_drag,
        'elements': cmd_elements,
        'readtext': cmd_readtext,
        'clickname': cmd_clickname,
        'clickcoord': cmd_clickcoord,
        'mousemove': cmd_mousemove,
        'typetext': cmd_typetext,
        'findtext': cmd_findtext,
        'readocr': cmd_readocr,
    }

    fn = commands.get(args.command)
    if fn:
        rc = fn(args)
        return rc if isinstance(rc, int) else 0
    else:
        parser.print_help()
        return 1


if __name__ == '__main__':
    sys.exit(main())
