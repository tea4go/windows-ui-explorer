# -*- coding: utf-8 -*-
"""浏览器内容提取工具 — 从浏览器窗口提取结构化内容。

使用 uiautomation 库实现，支持 Chrome、Firefox、Edge、Brave、Opera、Vivaldi、Arc 等主流浏览器。

用法:
  python read_webpage.py                                      # 读取当前活跃浏览器
  python read_webpage.py --title "Chrome"                     # 指定浏览器窗口
  python read_webpage.py --title "Chrome" --buttons           # 包含按钮
  python read_webpage.py --title "Chrome" --links             # 包含链接
  python read_webpage.py --title "Chrome" --full              # 完整提取
  python read_webpage.py --title "Chrome" --json              # JSON 格式输出

示例:
  python read_webpage.py
  python read_webpage.py --title Chrome --buttons
  python read_webpage.py --title Edge --links --json
  python read_webpage.py --title Firefox --full
"""
import sys
import os
import argparse
import json

sys.stdout.reconfigure(encoding='utf-8')

SKILL_DIR = os.path.dirname(os.path.abspath(__file__))

# 浏览器窗口标题关键词
BROWSER_NAMES = ['chrome', 'firefox', 'edge', 'brave', 'opera', 'vivaldi', 'arc']


def _is_browser_window(title):
    """判断窗口标题是否属于浏览器"""
    title_lower = title.lower()
    return any(browser in title_lower for browser in BROWSER_NAMES)


def _find_browser_window(title_hint=None):
    """查找浏览器窗口"""
    import uiautomation as auto
    root = auto.GetRootControl()

    for w in root.GetChildren():
        try:
            name = w.Name or ''
        except Exception:
            continue

        if not name:
            continue

        if title_hint:
            if title_hint.lower() in name.lower():
                return w, name
        elif _is_browser_window(name):
            return w, name

    return None, None


def _extract_content(window, include_buttons=False, include_links=False, full=False, max_text=50):
    """从浏览器窗口提取结构化内容"""
    content = {
        'title': '',
        'headings': [],
        'text': [],
        'buttons': [],
        'links': [],
        'inputs': [],
        'images': [],
    }

    try:
        content['title'] = window.Name or ''
    except Exception:
        pass

    try:
        for ctrl in window.GetChildren():
            _collect_web_content(ctrl, content, include_buttons, include_links, full,
                                 depth=0, max_depth=12)
    except Exception as e:
        content['error'] = str(e)

    # 去重文本
    seen = set()
    unique = []
    for t in content['text']:
        if t not in seen:
            seen.add(t)
            unique.append(t)
    content['text'] = unique[:max_text]

    # 移除空字段
    return {k: v for k, v in content.items() if v}


def _collect_web_content(ctrl, content, include_buttons, include_links, full, depth, max_depth):
    """递归收集网页内容"""
    if depth > max_depth:
        return
    try:
        ctrl_type = ctrl.ControlTypeName
        name = ''
        try:
            name = ctrl.Name or ''
        except Exception:
            pass

        # 截断过长文本
        if len(name) > 1000:
            name = name[:1000] + '...'

        if not name and ctrl_type not in ('EditControl', 'DocumentControl', 'ImageControl'):
            # 无名称控件仍需遍历子控件
            for child in ctrl.GetChildren():
                _collect_web_content(child, content, include_buttons, include_links, full,
                                      depth + 1, max_depth)
            return

        # 文本内容
        if ctrl_type == 'TextControl' and name:
            if len(name) < 100 and (name.isupper() or name.endswith(':')):
                if name not in content['headings']:
                    content['headings'].append(name)
            else:
                content['text'].append(name)

        # 按钮
        elif ctrl_type == 'ButtonControl' and name:
            if include_buttons or full:
                elem = {'name': name, 'type': 'Button'}
                try:
                    r = ctrl.BoundingRectangle
                    elem['cx'] = (r.left + r.right) // 2
                    elem['cy'] = (r.top + r.bottom) // 2
                except Exception:
                    pass
                content['buttons'].append(elem)

        # 链接
        elif ctrl_type == 'HyperlinkControl' and name:
            if include_links or full:
                elem = {'name': name, 'type': 'Hyperlink'}
                try:
                    r = ctrl.BoundingRectangle
                    elem['cx'] = (r.left + r.right) // 2
                    elem['cy'] = (r.top + r.bottom) // 2
                except Exception:
                    pass
                # 尝试获取 URL
                try:
                    auto_id = ctrl.AutomationId or ''
                    if auto_id.startswith('http'):
                        elem['url'] = auto_id
                except Exception:
                    pass
                content['links'].append(elem)

        # 输入框
        elif ctrl_type in ('EditControl', 'ComboBoxControl') and full:
            elem = {'name': name, 'type': ctrl_type.replace('Control', '')}
            try:
                vp = ctrl.GetValuePattern()
                if vp:
                    elem['value'] = (vp.Value or '')[:200]
            except Exception:
                pass
            content['inputs'].append(elem)

        # 图片
        elif ctrl_type == 'ImageControl' and full:
            content['images'].append({'name': name, 'type': 'Image'})

        # 递归子控件
        for child in ctrl.GetChildren():
            _collect_web_content(child, content, include_buttons, include_links, full,
                                  depth + 1, max_depth)

    except Exception:
        pass


# ============ 主入口 ============

def main():
    parser = argparse.ArgumentParser(
        description='浏览器内容提取工具 (uiautomation)',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__)
    parser.add_argument('--title', default='', help='浏览器窗口标题（部分匹配）')
    parser.add_argument('--buttons', '-b', action='store_true', help='包含按钮')
    parser.add_argument('--links', '-l', action='store_true', help='包含链接')
    parser.add_argument('--full', '-f', action='store_true', help='完整提取（按钮+链接+输入框+图片）')
    parser.add_argument('--json', '-j', action='store_true', help='JSON 格式输出')
    parser.add_argument('--max-text', type=int, default=50, help='最大文本条目数（默认50）')

    args = parser.parse_args()

    window, title = _find_browser_window(args.title or None)

    if not window:
        print('未找到浏览器窗口')
        # 列出可用窗口
        try:
            import uiautomation as auto
            root = auto.GetRootControl()
            print('\n可用窗口:')
            for w in root.GetChildren():
                try:
                    n = w.Name or ''
                except Exception:
                    continue
                if n:
                    print(f'  - {n}')
        except Exception:
            pass
        return 1

    content = _extract_content(
        window,
        include_buttons=args.buttons,
        include_links=args.links,
        full=args.full,
        max_text=args.max_text,
    )

    if args.json:
        print(json.dumps(content, indent=2, ensure_ascii=False))
    else:
        print(f'页面: {content.get("title", "未知")}\n')

        if 'headings' in content:
            print('=== 标题 ===')
            for h in content['headings'][:20]:
                print(f'  # {h}')
            print()

        if 'text' in content:
            print('=== 文本内容 ===')
            for t in content['text']:
                display = t.replace('\n', ' ').replace('\r', '')[:200]
                print(f'  {display}')
            print()

        if 'buttons' in content:
            print('=== 按钮 ===')
            for btn in content['buttons'][:20]:
                coords = f' @ ({btn["cx"]},{btn["cy"]})' if 'cx' in btn else ''
                print(f'  [{btn["name"]}]{coords}')
            print()

        if 'links' in content:
            print('=== 链接 ===')
            for link in content['links'][:30]:
                url = f' -> {link["url"]}' if 'url' in link else ''
                coords = f' @ ({link["cx"]},{link["cy"]})' if 'cx' in link else ''
                print(f'  {link["name"]}{url}{coords}')
            print()

        if 'inputs' in content:
            print('=== 输入框 ===')
            for inp in content['inputs'][:10]:
                print(f'  [{inp.get("name", "")}]: {inp.get("value", "")}')
            print()

    return 0


if __name__ == '__main__':
    sys.exit(main())
