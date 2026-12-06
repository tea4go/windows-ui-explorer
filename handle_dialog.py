# -*- coding: utf-8 -*-
"""Windows 对话框处理工具 — 检测、读取、交互 Windows 对话框。

使用 uiautomation 库实现，支持标准 Windows 对话框（#32770）、消息框、确认框、保存/打开��话框等。

用法:
  python handle_dialog.py list                                        # 列出所有打开的对话框
  python handle_dialog.py read                                        # 读取当前对话框内容
  python handle_dialog.py read --class CLASS                          # 读取指定窗口的对话框
  python handle_dialog.py click "OK"                                  # 点击对话框中的按钮
  python handle_dialog.py type "myfile.txt"                           # 在对话框文本框中输入
  python handle_dialog.py type "text" --field 0                      # 输入到指定序号的文本框
  python handle_dialog.py dismiss                                     # 自动关闭对话框
  python handle_dialog.py wait --timeout 10                          # 等待对话框出现
  python handle_dialog.py wait "Save As" --timeout 5                 # 等待特定对话框

示例:
  python handle_dialog.py list
  python handle_dialog.py read --json
  python handle_dialog.py click "Save"
  python handle_dialog.py type "C:\\temp\\file.txt" --field 0
  python handle_dialog.py dismiss
  python handle_dialog.py wait "确认" --timeout 5
"""
import sys
import os
import time
import argparse
import json

sys.stdout.reconfigure(encoding='utf-8')

SKILL_DIR = os.path.dirname(os.path.abspath(__file__))


# ============ 对话框检测 ============

# 标准 Windows 对话框类名
DIALOG_CLASSES = ['#32770', 'Dialog', 'MessageBox', 'Alert', 'Popup']

# 对话框标题关键词（小写匹配）
DIALOG_KEYWORDS = ['dialog', 'save', 'open', 'confirm', 'warning', 'error', 'alert', 'question']

# 自动关闭按钮名称（小写匹配）
DISMISS_BUTTONS = ['ok', 'close', 'cancel', 'yes', 'no', 'dismiss', 'got it', 'accept', 'done',
                   '确定', '关闭', '取消', '是', '否']


def _find_dialogs():
    """查找所有打开的对话框窗口"""
    import uiautomation as auto
    root = auto.GetRootControl()
    dialogs = []

    for w in root.GetChildren():
        try:
            name = w.Name or ''
            class_name = w.ClassName or ''
            ctrl_type = w.ControlTypeName
        except Exception:
            continue

        if not name and not class_name:
            continue

        is_dialog = (
            any(dc.lower() in class_name.lower() for dc in DIALOG_CLASSES) or
            any(kw in name.lower() for kw in DIALOG_KEYWORDS)
        )

        if is_dialog and name:
            rect_str = ''
            try:
                r = w.BoundingRectangle
                rect_str = f'({r.left},{r.top},{r.right},{r.bottom})'
            except Exception:
                pass
            dialogs.append({
                'title': name,
                'class': class_name,
                'type': ctrl_type,
                'rect': rect_str,
                'ctrl': w,
            })

    return dialogs


def _read_dialog_content(window):
    """读取对话框内所有内容"""
    content = {
        'title': '',
        'messages': [],
        'buttons': [],
        'text_fields': [],
        'checkboxes': [],
        'dropdowns': [],
        'list_items': [],
    }

    try:
        content['title'] = window.Name or ''
    except Exception:
        pass

    try:
        for ctrl in window.GetChildren():
            _collect_dialog_child(ctrl, content, depth=0, max_depth=5)
    except Exception as e:
        print(f'读取对话框内容失败: {e}', file=sys.stderr)

    # 移除空字段
    return {k: v for k, v in content.items() if v}


def _collect_dialog_child(ctrl, content, depth, max_depth):
    """递归收集对话框子控件"""
    if depth > max_depth:
        return
    try:
        ctrl_type = ctrl.ControlTypeName
        name = ''
        try:
            name = ctrl.Name or ''
        except Exception:
            pass

        # 按钮
        if ctrl_type == 'ButtonControl' and name:
            elem = {'name': name, 'enabled': True}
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
            content['buttons'].append(elem)

        # 文本消息
        elif ctrl_type in ('TextControl',) and name:
            content['messages'].append(name)

        # 文本输入框
        elif ctrl_type in ('EditControl', 'ComboBoxControl'):
            elem = {'name': name, 'type': ctrl_type, 'enabled': True}
            try:
                elem['enabled'] = ctrl.IsEnabled
            except Exception:
                pass
            try:
                vp = ctrl.GetValuePattern()
                if vp:
                    elem['value'] = vp.Value or ''
            except Exception:
                pass
            content['text_fields'].append(elem)

        # 复选框
        elif ctrl_type == 'CheckBoxControl':
            elem = {'name': name, 'enabled': True}
            try:
                elem['enabled'] = ctrl.IsEnabled
            except Exception:
                pass
            content['checkboxes'].append(elem)

        # 列表项
        elif ctrl_type == 'ListItemControl' and name:
            content['list_items'].append(name)

        # 递归子控件
        for child in ctrl.GetChildren():
            _collect_dialog_child(child, content, depth + 1, max_depth)

    except Exception:
        pass


def _click_dialog_button(window, button_name):
    """在对话框中点击指定按钮"""
    target = button_name.lower()
    for ctrl in window.GetChildren():
        result = _find_button_recursive(ctrl, target, depth=0, max_depth=5)
        if result:
            try:
                result.Click()
                try:
                    return True, f'已点击按钮: {result.Name}'
                except Exception:
                    return True, f'已点击按钮: {button_name}'
            except Exception as e:
                return False, f'点击失败: {e}'
    return False, f'未找到按钮: {button_name}'


def _find_button_recursive(ctrl, target_lower, depth, max_depth):
    """递归查找按钮"""
    if depth > max_depth:
        return None
    try:
        ctrl_type = ctrl.ControlTypeName
        name = ''
        try:
            name = ctrl.Name or ''
        except Exception:
            pass

        if ctrl_type == 'ButtonControl' and target_lower in name.lower():
            try:
                if ctrl.IsEnabled:
                    return ctrl
            except Exception:
                pass

        for child in ctrl.GetChildren():
            result = _find_button_recursive(child, target_lower, depth + 1, max_depth)
            if result:
                return result
    except Exception:
        pass
    return None


def _type_in_dialog(window, text, field_index=0):
    """在对话框文本框中输入文本"""
    fields = []
    _collect_edit_fields(window, fields, depth=0, max_depth=5)

    if not fields:
        return False, '对话框中未找到文本框'

    if field_index >= len(fields):
        return False, f'文本框序号 {field_index} 超出范围（共 {len(fields)} 个）'

    field = fields[field_index]
    try:
        field.Click()
        time.sleep(0.2)
        # 尝试用 SendKeys 输入
        import pyperclip
        import pyautogui
        pyperclip.copy(text)
        pyautogui.hotkey('ctrl', 'a')
        time.sleep(0.1)
        pyautogui.hotkey('ctrl', 'v')
        return True, f'已在文本框 {field_index} 输入: {text}'
    except Exception as e:
        return False, f'输入失败: {e}'


def _collect_edit_fields(ctrl, fields, depth, max_depth):
    """递归收集编辑框"""
    if depth > max_depth:
        return
    try:
        ctrl_type = ctrl.ControlTypeName
        if ctrl_type in ('EditControl', 'ComboBoxControl'):
            try:
                if ctrl.IsEnabled:
                    fields.append(ctrl)
            except Exception:
                pass
        for child in ctrl.GetChildren():
            _collect_edit_fields(child, fields, depth + 1, max_depth)
    except Exception:
        pass


def _dismiss_dialog(window):
    """尝试自动关闭对话框"""
    for btn_name in DISMISS_BUTTONS:
        success, msg = _click_dialog_button(window, btn_name)
        if success:
            return True, msg

    # 尝试发送 ESC 键
    try:
        import pyautogui
        pyautogui.press('escape')
        return True, '已发送 ESC 键'
    except Exception:
        pass

    return False, '未找到可关闭的按钮'


# ============ 子命令实现 ============

def cmd_list(args):
    """列出所有打开的对话框"""
    dialogs = _find_dialogs()
    if args.json:
        output = [{k: v for k, v in d.items() if k != 'ctrl'} for d in dialogs]
        print(json.dumps(output, indent=2, ensure_ascii=False))
    else:
        if not dialogs:
            print('未发现打开的对话框')
        else:
            print(f'发现 {len(dialogs)} 个对话框:\n')
            for i, d in enumerate(dialogs):
                print(f'{i + 1}. {d["title"]}')
                print(f'   类名: {d["class"]}, 类型: {d["type"]}')
                print()
    return 0


def cmd_read(args):
    """读取对话框内容"""
    dialogs = _find_dialogs()

    target = None
    if args.wnd_class:
        win = None
        import uiautomation as auto
        root = auto.GetRootControl()
        for w in root.GetChildren():
            try:
                if w.ClassName and args.wnd_class in w.ClassName:
                    win = w
                    break
            except Exception:
                continue
        if not win:
            print(f'未找到窗口: class={args.wnd_class}', file=sys.stderr)
            return 1
        target = win
    elif dialogs:
        target = dialogs[0]['ctrl']
    else:
        print('未发现对话框', file=sys.stderr)
        return 1

    content = _read_dialog_content(target)
    if args.json:
        print(json.dumps(content, indent=2, ensure_ascii=False))
    else:
        print(f'对话框: {content.get("title", "未知")}\n')
        if 'messages' in content:
            print('消息:')
            for msg in content['messages']:
                print(f'  {msg}')
            print()
        if 'buttons' in content:
            print('按钮:')
            for btn in content['buttons']:
                enabled = '' if btn.get('enabled', True) else ' [禁用]'
                coords = f' @ ({btn["cx"]},{btn["cy"]})' if 'cx' in btn else ''
                print(f'  [{btn["name"]}]{coords}{enabled}')
            print()
        if 'text_fields' in content:
            print('文本框:')
            for i, field in enumerate(content['text_fields']):
                value = field.get('value', '(空)')
                print(f'  {i}: {value}')
            print()
        if 'checkboxes' in content:
            print('复选框:')
            for cb in content['checkboxes']:
                print(f'  [{cb["name"]}]')
            print()
        if 'list_items' in content:
            print('列表项:')
            for item in content['list_items']:
                print(f'  {item}')
            print()

    return 0


def cmd_click(args):
    """点击对话框按钮"""
    if not args.button:
        print('请指定按钮名称', file=sys.stderr)
        return 1

    dialogs = _find_dialogs()
    if args.wnd_class:
        import uiautomation as auto
        root = auto.GetRootControl()
        target = None
        for w in root.GetChildren():
            try:
                if w.ClassName and args.wnd_class in w.ClassName:
                    target = w
                    break
            except Exception:
                continue
        if not target:
            print(f'未找到窗口: class={args.wnd_class}', file=sys.stderr)
            return 1
    elif dialogs:
        target = dialogs[0]['ctrl']
    else:
        print('未发现对话框', file=sys.stderr)
        return 1

    success, msg = _click_dialog_button(target, args.button)
    print(msg)
    return 0 if success else 1


def cmd_type(args):
    """在对话框文本框中输入"""
    if not args.text:
        print('请指定要输入的文本', file=sys.stderr)
        return 1

    dialogs = _find_dialogs()
    if dialogs:
        target = dialogs[0]['ctrl']
    else:
        print('未发现对话框', file=sys.stderr)
        return 1

    success, msg = _type_in_dialog(target, args.text, args.field)
    print(msg)
    return 0 if success else 1


def cmd_dismiss(args):
    """自动关闭对话框"""
    dialogs = _find_dialogs()
    if not dialogs:
        print('没有需要关闭的对话框')
        return 0

    target = dialogs[0]['ctrl']
    success, msg = _dismiss_dialog(target)
    print(msg)
    return 0 if success else 1


def cmd_wait(args):
    """等待对话框出现"""
    timeout = args.timeout or 10
    dialog_title = args.dialog_title
    start = time.time()

    while time.time() - start < timeout:
        dialogs = _find_dialogs()

        if dialog_title:
            for d in dialogs:
                if dialog_title.lower() in d['title'].lower():
                    elapsed = time.time() - start
                    print(f'对话框已出现: {d["title"]} ({elapsed:.1f}秒)')
                    return 0
        elif dialogs:
            elapsed = time.time() - start
            print(f'对话框已出现: {dialogs[0]["title"]} ({elapsed:.1f}秒)')
            return 0

        time.sleep(0.5)

    print(f'等待对话框超时 ({timeout}秒)', file=sys.stderr)
    return 1


# ============ 主入口 ============

def main():
    parser = argparse.ArgumentParser(
        description='Windows 对话框处理工具 (uiautomation)',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__)
    sub = parser.add_subparsers(dest='command')

    # ---- list ----
    p_list = sub.add_parser('list', help='列出所有打开的对话框')
    p_list.add_argument('--json', action='store_true', help='JSON 格式输出')

    # ---- read ----
    p_read = sub.add_parser('read', help='读取对话框内容')
    p_read.add_argument('--class', dest='wnd_class', default='', help='窗口类名过滤')
    p_read.add_argument('--json', action='store_true', help='JSON 格式输出')

    # ---- click ----
    p_click = sub.add_parser('click', help='点击对话框按钮')
    p_click.add_argument('button', help='按钮名称')
    p_click.add_argument('--class', dest='wnd_class', default='', help='窗口类名过滤')

    # ---- type ----
    p_type = sub.add_parser('type', help='在对话框文本框中输入')
    p_type.add_argument('text', help='要输入的文本')
    p_type.add_argument('--field', type=int, default=0, help='文本框序号（默认0）')

    # ---- dismiss ----
    sub.add_parser('dismiss', help='自动关闭对话框')

    # ---- wait ----
    p_wait = sub.add_parser('wait', help='等待对话框出现')
    p_wait.add_argument('dialog_title', nargs='?', default='', help='对话框标题（部分匹配）')
    p_wait.add_argument('--timeout', type=int, default=10, help='超时秒数（默认10）')

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return 0

    commands = {
        'list': cmd_list,
        'read': cmd_read,
        'click': cmd_click,
        'type': cmd_type,
        'dismiss': cmd_dismiss,
        'wait': cmd_wait,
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
