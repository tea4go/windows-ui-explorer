# -*- coding: utf-8 -*-
"""遍历 Windows UI 程序的控件树，生成 UI 教程 Markdown 文件。

通过 Microsoft UI Automation API 递归遍历目标窗口的所有控件，
收集控件类型、名称、类名、自动化 ID、层级关系等信息，
最终生成结构化的 Markdown 使用教程。

用法:
  python ui_explorer.py                              # 显示帮助
  python ui_explorer.py <窗口类名或标题关键字>         # 遍历指定窗口
  python ui_explorer.py <窗口类名> --depth 8          # 指定遍历深度（默认6）
  python ui_explorer.py <窗口类名> -o UI教程.md        # 指定输出文件名
  python ui_explorer.py <窗口类名> --menu             # 展开并遍历所有菜单项
  python ui_explorer.py <窗口类名> --screenshot        # 同时截取窗口截图

示例:
  python ui_explorer.py Notepad
  python ui_explorer.py Notepad -o Notepad_UI教程.md
  python ui_explorer.py Notepad --menu --depth 8
"""
import sys
import os
import time
import argparse

sys.stdout.reconfigure(encoding='utf-8')

import uiautomation as auto


# ---- 控件类型中文映射 ----
TYPE_CN = {
    'ButtonControl': '按钮',
    'CalendarControl': '日历',
    'CheckBoxControl': '复选框',
    'ComboBoxControl': '下拉框',
    'DataItemControl': '数据项',
    'DocumentControl': '文档',
    'EditControl': '文本框',
    'GridControl': '网格',
    'GroupControl': '分组',
    'HeaderControl': '标题栏',
    'HyperlinkControl': '超链接',
    'ImageControl': '图片',
    'ListControl': '列表',
    'ListItemControl': '列表项',
    'MenuControl': '菜单',
    'MenuBarControl': '菜单栏',
    'MenuItemControl': '菜单项',
    'PaneControl': '面板',
    'ProgressBarControl': '进度条',
    'RadioButtonControl': '单选按钮',
    'ScrollBarControl': '滚动条',
    'SliderControl': '滑块',
    'SpinnerControl': '数值调节',
    'SplitButtonControl': '拆分按钮',
    'StatusBarControl': '状态栏',
    'TabControl': '选项卡',
    'TabItemControl': '选项卡页',
    'TableControl': '表格',
    'TextControl': '文本',
    'ThumbControl': '拖动块',
    'TitleBarControl': '标题栏',
    'ToolBarControl': '工具栏',
    'ToolTipControl': '提示',
    'TreeControl': '树形控件',
    'TreeItemControl': '树形项',
    'WindowControl': '窗口',
}

# 需要展开遍历子项的控件类型
EXPANDABLE_TYPES = {'MenuControl', 'MenuBarControl', 'TabControl', 'ToolBarControl',
                    'TreeControl', 'ComboBoxControl', 'GroupControl', 'PaneControl'}

# 用于教程的功能性控件类型
FUNCTIONAL_TYPES = {'ButtonControl', 'MenuItemControl', 'EditControl', 'CheckBoxControl',
                    'RadioButtonControl', 'ComboBoxControl', 'TabControl', 'TabItemControl',
                    'ListControl', 'ListItemControl', 'SliderControl', 'SpinnerControl',
                    'ToolBarControl', 'HyperlinkControl', 'SplitButtonControl'}


class UIControlInfo:
    """记录一个 UI 控件的信息"""
    __slots__ = ('control_type', 'name', 'class_name', 'auto_id', 'depth',
                 'children', 'rect', 'is_enabled', 'shortcut', 'value',
                 'description', 'has_children')

    def __init__(self):
        self.control_type = ''
        self.name = ''
        self.class_name = ''
        self.auto_id = ''
        self.depth = 0
        self.children = []
        self.rect = (0, 0, 0, 0)
        self.is_enabled = True
        self.shortcut = ''
        self.value = ''
        self.description = ''
        self.has_children = False


def _safe_name(ctrl):
    """安全获取控件名称"""
    try:
        return ctrl.Name or ''
    except Exception:
        return ''


def _safe_class(ctrl):
    """安全获取类名"""
    try:
        return ctrl.ClassName or ''
    except Exception:
        return ''


def _safe_auto_id(ctrl):
    """安全获取自动化 ID"""
    try:
        return ctrl.AutomationId or ''
    except Exception:
        return ''


def _safe_enabled(ctrl):
    """安全获取启用状态"""
    try:
        return ctrl.IsEnabled
    except Exception:
        return True


def _safe_rect(ctrl):
    """安全获取位置矩形"""
    try:
        r = ctrl.BoundingRectangle
        return (r.left, r.top, r.right, r.bottom)
    except Exception:
        return (0, 0, 0, 0)


def _safe_value(ctrl):
    """安全获取控件值"""
    try:
        vp = ctrl.GetValuePattern()
        if vp:
            return vp.Value or ''
    except Exception:
        pass
    return ''


def _extract_shortcut(name):
    """从名称中提取快捷键提示（括号中的内容）"""
    if not name:
        return ''
    import re
    # 匹配 (Ctrl+S), (F1), (Alt+F4) 等
    m = re.search(r'\(([A-Za-z+\d]+)\)$', name)
    if m:
        return m.group(1)
    # 匹配中文快捷键提示，如 文件(F) -> F
    m = re.search(r'\(([A-Z\d]+)\)', name)
    if m:
        return m.group(1)
    return ''


def _clean_name(name):
    """清理名称，去掉快捷键后缀"""
    if not name:
        return ''
    import re
    return re.sub(r'\s*\([A-Z\d]+\)\s*$', '', name).strip()


def collect_control(ctrl, depth=0, max_depth=6):
    """收集单个控件信息"""
    info = UIControlInfo()
    info.control_type = ctrl.ControlTypeName
    info.name = _safe_name(ctrl)
    info.class_name = _safe_class(ctrl)
    info.auto_id = _safe_auto_id(ctrl)
    info.depth = depth
    info.rect = _safe_rect(ctrl)
    info.is_enabled = _safe_enabled(ctrl)
    info.shortcut = _extract_shortcut(info.name)
    info.value = _safe_value(ctrl)
    info.has_children = False

    if depth < max_depth:
        try:
            children = ctrl.GetChildren()
            if children:
                info.has_children = True
                for child in children:
                    child_info = collect_control(child, depth + 1, max_depth)
                    if child_info:
                        info.children.append(child_info)
        except Exception:
            pass

    return info


def find_target_window(keyword):
    """查找目标窗口"""
    root = auto.GetRootControl()
    candidates = []

    for win in root.GetChildren():
        name = _safe_name(win)
        cls = _safe_class(win)
        # 按类名或标题匹配
        if (keyword.lower() in cls.lower() or
            keyword.lower() in name.lower()):
            candidates.append((win, name, cls))

    if not candidates:
        return None, []

    return candidates, candidates[0][0] if len(candidates) == 1 else None


def collect_menus(window, max_depth=3):
    """展开并收集菜单项"""
    menus = []
    menu_bars = []

    # 查找所有菜单栏
    for child in window.GetChildren():
        if child.ControlTypeName == 'MenuBarControl':
            menu_bars.append(child)
        if child.ControlTypeName == 'TitleBarControl':
            for tc in child.GetChildren():
                if tc.ControlTypeName == 'MenuBarControl':
                    menu_bars.append(tc)

    for bar in menu_bars:
        bar_name = _safe_name(bar)
        for mi in bar.GetChildren():
            menu_info = {
                'menu_bar': bar_name,
                'name': _safe_name(mi),
                'items': []
            }
            shortcut = _extract_shortcut(menu_info['name'])
            if shortcut:
                menu_info['shortcut_key'] = shortcut

            # 点击展开菜单
            try:
                mi.Click()
                time.sleep(0.3)

                # 查找弹出菜单
                for popup in window.GetChildren():
                    if popup.ControlTypeName == 'MenuControl':
                        for item in popup.GetChildren():
                            item_info = {
                                'name': _safe_name(item),
                                'type': item.ControlTypeName,
                                'shortcut': _extract_shortcut(_safe_name(item)),
                            }
                            menu_info['items'].append(item_info)
                        break
            except Exception:
                pass
            finally:
                try:
                    auto.SendKeys('{Esc}')
                    time.sleep(0.2)
                except Exception:
                    pass

            menus.append(menu_info)

    return menus


# ---- Markdown 生成 ----

def _type_cn(ctrl_type):
    """控件类型转中文"""
    return TYPE_CN.get(ctrl_type, ctrl_type.replace('Control', ''))


def _count_controls(info, counter=None):
    """统计各类型控件数量"""
    if counter is None:
        counter = {}
    t = info.control_type
    counter[t] = counter.get(t, 0) + 1
    for child in info.children:
        _count_controls(child, counter)
    return counter


def _generate_tree_lines(info, lines, max_depth=10, depth=0):
    """生成控件树缩进文本"""
    if depth > max_depth:
        return
    indent = '    ' * depth
    type_cn = _type_cn(info.control_type)
    name_display = _clean_name(info.name)
    parts = [f'{type_cn}']
    if name_display:
        parts.append(f'"{name_display}"')
    if info.auto_id:
        parts.append(f'ID={info.auto_id}')
    if info.shortcut:
        parts.append(f'快捷键={info.shortcut}')
    if not info.is_enabled:
        parts.append('(禁用)')

    lines.append(f'{indent}- {" ".join(parts)}')
    for child in info.children:
        _generate_tree_lines(child, lines, max_depth, depth + 1)


def _extract_buttons(info, buttons):
    """提取所有按钮类控件"""
    if info.control_type in ('ButtonControl', 'SplitButtonControl'):
        btn_name = _clean_name(info.name)
        if btn_name:
            buttons.append({
                'name': btn_name,
                'type': _type_cn(info.control_type),
                'shortcut': info.shortcut,
                'auto_id': info.auto_id,
                'enabled': info.is_enabled,
            })
    for child in info.children:
        _extract_buttons(child, buttons)


def _extract_inputs(info, inputs):
    """提取所有输入类控件"""
    if info.control_type in ('EditControl', 'ComboBoxControl', 'CheckBoxControl',
                             'RadioButtonControl', 'SliderControl', 'SpinnerControl'):
        input_name = _clean_name(info.name)
        inputs.append({
            'name': input_name or '(未命名)',
            'type': _type_cn(info.control_type),
            'value': info.value,
            'auto_id': info.auto_id,
        })
    for child in info.children:
        _extract_inputs(child, inputs)


def _extract_panels(info, panels, depth=0):
    """提取面板/分组信息"""
    if info.control_type in ('PaneControl', 'GroupControl', 'TabControl'):
        panel_name = _clean_name(info.name)
        if panel_name and info.has_children:
            panels.append({
                'name': panel_name,
                'type': _type_cn(info.control_type),
                'depth': depth,
                'child_count': len(info.children),
            })
    for child in info.children:
        _extract_panels(child, panels, depth + 1)


def generate_markdown(info, menus, window_name, window_class, output_path):
    """生成 UI 教程 Markdown 文件"""
    lines = []
    L = lines.append

    # 标题
    L(f'# {window_name} UI 使用教程')
    L('')
    L(f'> 由 `windows-ui-explorer` 技能自动生成')
    L(f'> 窗口类名: `{window_class}`')
    L('')

    # 目录
    L('## 目录')
    L('')
    L('- [1. 窗口概览](#1-窗口概览)')
    L('- [2. 控件树结构](#2-控件树结构)')
    L('- [3. 菜单功能](#3-菜单功能)')
    L('- [4. 工具栏按钮](#4-工具栏按钮)')
    L('- [5. 输入控件](#5-输入控件)')
    L('- [6. 面板与分组](#6-面板与分组)')
    L('- [7. 快捷键汇总](#7-快捷键汇总)')
    L('')

    # 1. 窗口概览
    L('## 1. 窗口概览')
    L('')
    counter = _count_controls(info)
    total = sum(counter.values())
    L(f'窗口 **{window_name}** 共包含 **{total}** 个 UI 控件，分布如下：')
    L('')
    L('| 控件类型 | 数量 |')
    L('|----------|------|')
    for ctrl_type, count in sorted(counter.items(), key=lambda x: -x[1]):
        L(f'| {_type_cn(ctrl_type)} | {count} |')
    L('')

    # 2. 控件树
    L('## 2. 控件树结构')
    L('')
    L('```')
    tree_lines = []
    _generate_tree_lines(info, tree_lines, max_depth=8)
    for tl in tree_lines:
        L(tl)
    L('```')
    L('')

    # 3. 菜单功能
    L('## 3. 菜单功能')
    L('')
    if menus:
        for menu in menus:
            menu_name = _clean_name(menu['name'])
            L(f'### {menu_name}')
            L('')
            if menu.get('items'):
                L('| 菜单项 | 快捷键 |')
                L('|--------|--------|')
                for item in menu['items']:
                    item_name = _clean_name(item['name'])
                    if item_name and item_name != '':
                        sc = item.get('shortcut', '')
                        L(f'| {item_name} | {sc} |')
                L('')
            else:
                L('（未获取到子菜单项）')
                L('')
    else:
        L('该窗口没有菜单栏。')
        L('')

    # 4. 工具栏按钮
    L('## 4. 工具栏按钮')
    L('')
    buttons = []
    _extract_buttons(info, buttons)
    if buttons:
        L('| 按钮 | 类型 | 快捷键 | AutoID |')
        L('|------|------|--------|--------|')
        for btn in buttons:
            L(f'| {btn["name"]} | {btn["type"]} | {btn["shortcut"]} | {btn["auto_id"]} |')
        L('')
    else:
        L('该窗口没有发现按钮控件。')
        L('')

    # 5. 输入控件
    L('## 5. 输入控件')
    L('')
    inputs = []
    _extract_inputs(info, inputs)
    if inputs:
        L('| 控件 | 类型 | 当前值 | AutoID |')
        L('|------|------|--------|--------|')
        for inp in inputs:
            val = inp['value'][:30] if inp['value'] else ''
            L(f'| {inp["name"]} | {inp["type"]} | {val} | {inp["auto_id"]} |')
        L('')
    else:
        L('该窗口没有发现输入控件。')
        L('')

    # 6. 面板与分组
    L('## 6. 面板与分组')
    L('')
    panels = []
    _extract_panels(info, panels)
    if panels:
        for panel in panels:
            indent = '  ' * (panel['depth'] - 1) if panel['depth'] > 1 else ''
            L(f'{indent}- **{panel["name"]}** ({panel["type"]}, {panel["child_count"]} 个子控件)')
        L('')
    else:
        L('该窗口没有发现面板/分组控件。')
        L('')

    # 7. 快捷键汇总
    L('## 7. 快捷键汇总')
    L('')
    shortcuts = []

    # 从菜单收集快捷键
    for menu in menus:
        for item in menu.get('items', []):
            if item.get('shortcut'):
                shortcuts.append({
                    'key': item['shortcut'],
                    'action': _clean_name(item['name']),
                    'source': f'菜单 {_clean_name(menu["name"])}',
                })

    # 从按钮收集快捷键
    for btn in buttons:
        if btn.get('shortcut'):
            shortcuts.append({
                'key': btn['shortcut'],
                'action': btn['name'],
                'source': '按钮',
            })

    if shortcuts:
        L('| 快捷键 | 功能 | 来源 |')
        L('|--------|------|------|')
        for sc in shortcuts:
            L(f'| {sc["key"]} | {sc["action"]} | {sc["source"]} |')
        L('')
    else:
        L('未检测到快捷键信息。')
        L('')

    # 写入文件
    content = '\n'.join(lines)
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(content)

    return total


# ---- 主流程 ----

def main():
    parser = argparse.ArgumentParser(
        description='遍历 Windows UI 程序控件树，生成 UI 教程')
    parser.add_argument('window', help='目标窗口的类名或标题关键字')
    parser.add_argument('--depth', type=int, default=6, help='遍历深度（默认6）')
    parser.add_argument('-o', '--output', default='', help='输出文件名（默认: <窗口名>_UI教程.md）')
    parser.add_argument('--menu', action='store_true', help='展开并遍历所有菜单项')
    parser.add_argument('--screenshot', action='store_true', help='截取窗口截图（需 pyautogui）')
    args = parser.parse_args()

    print(f'正在查找窗口: {args.window}')

    # 查找窗口
    root = auto.GetRootControl()
    matches = []
    for win in root.GetChildren():
        name = _safe_name(win)
        cls = _safe_class(win)
        kw = args.window.lower()
        if kw in cls.lower() or kw in name.lower():
            matches.append((win, name, cls))

    if not matches:
        print(f'未找到匹配的窗口: {args.window}')
        print()
        print('当前顶层窗口列表:')
        for w in root.GetChildren():
            n = _safe_name(w)
            c = _safe_class(w)
            if n or c:
                print(f'  {c}: {n}')
        sys.exit(1)

    if len(matches) > 1:
        print(f'找到 {len(matches)} 个匹配窗口:')
        for i, (w, n, c) in enumerate(matches):
            print(f'  [{i+1}] {c}: {n}')
        # 选第一个
        target = matches[0][0]
        target_name = matches[0][1]
        target_class = matches[0][2]
        print(f'使用第一个: {target_name}')
    else:
        target = matches[0][0]
        target_name = matches[0][1]
        target_class = matches[0][2]

    print(f'目标窗口: {target_name} [{target_class}]')

    # 激活窗口
    try:
        target.SetFocus()
        time.sleep(0.5)
    except Exception:
        pass

    # 收集菜单
    menus = []
    if args.menu:
        print('正在遍历菜单...')
        menus = collect_menus(target, max_depth=args.depth)
        print(f'  找到 {len(menus)} 个菜单')

    # 遍历控件树
    print(f'正在遍历控件树 (深度={args.depth})...')
    info = collect_control(target, depth=0, max_depth=args.depth)
    print('  遍历完成')

    # 截图
    if args.screenshot:
        try:
            import pyautogui
            r = _safe_rect(target)
            if r[2] > r[0] and r[3] > r[1]:
                ss_name = args.output.replace('.md', '.png') if args.output else f'{target_class}_screenshot.png'
                pyautogui.screenshot(ss_name, region=(r[0], r[1], r[2]-r[0], r[3]-r[1]))
                print(f'  截图已保存: {ss_name}')
        except Exception as e:
            print(f'  截图失败: {e}')

    # 生成 Markdown
    output_path = args.output or f'{target_class}_UI教程.md'
    total = generate_markdown(info, menus, target_name, target_class, output_path)
    print(f'\n生成完成: {output_path}')
    print(f'  控件总数: {total}')
    print(f'  菜单数: {len(menus)}')


if __name__ == '__main__':
    main()
