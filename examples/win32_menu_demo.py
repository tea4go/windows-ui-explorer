# -*- coding: utf-8 -*-
"""通用 Win32/Delphi VCL 右键菜单操作示例。

演示如何在 UI Automation 控件树不完整时，用 ctypes 调用 Win32 API：
  1. 按窗口类名找到并激活主窗口
  2. 在标题栏区域右键，等待弹出菜单窗口（类名 #32768）
  3. 通过 MN_GETHMENU 取得菜单句柄并枚举菜单项
  4. 用 GetMenuItemRect 取精确坐标，按文本点击目标项

用法:
  python examples/win32_menu_demo.py --class TAppMain --list
  python examples/win32_menu_demo.py --class TAppMain --item "关于"
"""
import argparse
import ctypes
import ctypes.wintypes
import sys
import time

user32 = ctypes.windll.user32

user32.FindWindowW.argtypes = [ctypes.c_wchar_p, ctypes.c_wchar_p]
user32.FindWindowW.restype = ctypes.wintypes.HWND
user32.GetWindowRect.argtypes = [ctypes.wintypes.HWND, ctypes.POINTER(ctypes.wintypes.RECT)]
user32.GetWindowRect.restype = ctypes.c_bool
user32.GetWindowTextW.argtypes = [ctypes.wintypes.HWND, ctypes.c_wchar_p, ctypes.c_int]
user32.GetWindowTextW.restype = ctypes.c_int
user32.SetCursorPos.argtypes = [ctypes.c_int, ctypes.c_int]
user32.SetCursorPos.restype = ctypes.c_bool
user32.ShowWindow.argtypes = [ctypes.wintypes.HWND, ctypes.c_int]
user32.ShowWindow.restype = ctypes.c_bool
user32.SetForegroundWindow.argtypes = [ctypes.wintypes.HWND]
user32.SetForegroundWindow.restype = ctypes.c_bool
user32.SendMessageW.argtypes = [
    ctypes.wintypes.HWND,
    ctypes.c_uint,
    ctypes.c_void_p,
    ctypes.c_void_p,
]
user32.SendMessageW.restype = ctypes.c_void_p
user32.GetMenuStringW.argtypes = [
    ctypes.wintypes.HMENU,
    ctypes.c_uint,
    ctypes.c_wchar_p,
    ctypes.c_int,
    ctypes.c_uint,
]
user32.GetMenuStringW.restype = ctypes.c_int
user32.GetMenuItemCount.argtypes = [ctypes.wintypes.HMENU]
user32.GetMenuItemCount.restype = ctypes.c_int
user32.GetMenuItemRect.argtypes = [
    ctypes.wintypes.HWND,
    ctypes.wintypes.HMENU,
    ctypes.c_uint,
    ctypes.POINTER(ctypes.wintypes.RECT),
]
user32.GetMenuItemRect.restype = ctypes.c_bool

MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004
MOUSEEVENTF_RIGHTDOWN = 0x0008
MOUSEEVENTF_RIGHTUP = 0x0010
MN_GETHMENU = 0x01E1
MF_BYPOSITION = 0x0400


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", ctypes.c_long),
        ("dy", ctypes.c_long),
        ("mouseData", ctypes.c_ulong),
        ("dwFlags", ctypes.c_ulong),
        ("time", ctypes.c_ulong),
        ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong)),
    ]


class INPUT(ctypes.Structure):
    class _INPUT(ctypes.Union):
        _fields_ = [("mi", MOUSEINPUT)]

    _fields_ = [("type", ctypes.c_ulong), ("input", _INPUT)]


def send_mouse(flags):
    inp = INPUT()
    inp.type = 0  # INPUT_MOUSE
    inp.input.mi.dwFlags = flags
    extra = ctypes.c_ulong(0)
    inp.input.mi.dwExtraInfo = ctypes.pointer(extra)
    user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(inp))


def click(x, y):
    user32.SetCursorPos(x, y)
    time.sleep(0.03)
    send_mouse(MOUSEEVENTF_LEFTDOWN)
    time.sleep(0.03)
    send_mouse(MOUSEEVENTF_LEFTUP)


def right_click(x, y):
    user32.SetCursorPos(x, y)
    time.sleep(0.03)
    send_mouse(MOUSEEVENTF_RIGHTDOWN)
    time.sleep(0.05)
    send_mouse(MOUSEEVENTF_RIGHTUP)


def get_window_text(hwnd):
    buf = ctypes.create_unicode_buffer(256)
    user32.GetWindowTextW(hwnd, buf, 256)
    return buf.value


def open_context_menu(hwnd, rect):
    """在标题栏区域右键，返回弹出菜单窗口句柄。"""
    for dy, dx in ((20, 80), (30, 60), (10, 100), (40, 120)):
        right_click(int(rect.left) + dx, int(rect.top) + dy)
        time.sleep(0.3)
        menu = user32.FindWindowW("#32768", None)
        if menu:
            return menu
    return None


def enumerate_menu(hwnd, menu_hwnd):
    """返回 [(index, text, rect|None), ...]。"""
    hmenu = user32.SendMessageW(menu_hwnd, MN_GETHMENU, 0, 0)
    if not hmenu:
        return None
    count = user32.GetMenuItemCount(hmenu)
    items = []
    for i in range(count):
        buf = ctypes.create_unicode_buffer(256)
        user32.GetMenuStringW(hmenu, i, buf, 256, MF_BYPOSITION)
        item_rect = ctypes.wintypes.RECT()
        ok = user32.GetMenuItemRect(hwnd, hmenu, i, ctypes.byref(item_rect))
        items.append((i, buf.value, item_rect if ok else None))
    return items


def main():
    parser = argparse.ArgumentParser(description="Win32 右键菜单操作示例")
    parser.add_argument("--class", dest="class_name", required=True,
                        help="目标窗口类名，例如 TAppMain")
    parser.add_argument("--item", help="要点击的菜单项文本（包含匹配）")
    parser.add_argument("--list", action="store_true",
                        help="只枚举菜单项，不点击")
    args = parser.parse_args()

    hwnd = user32.FindWindowW(args.class_name, None)
    if not hwnd:
        print(f"未找到窗口类 {args.class_name!r}")
        return 1
    print(f"窗口: {get_window_text(hwnd)}")

    rect = ctypes.wintypes.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(rect))
    user32.ShowWindow(hwnd, 9)  # SW_RESTORE
    time.sleep(0.3)
    user32.SetForegroundWindow(hwnd)
    time.sleep(0.5)

    menu_hwnd = open_context_menu(hwnd, rect)
    if not menu_hwnd:
        print("右键菜单未出现")
        return 1

    items = enumerate_menu(hwnd, menu_hwnd)
    if items is None:
        print("无法获取菜单句柄")
        return 1

    for index, text, item_rect in items:
        where = ""
        if item_rect:
            where = f" ({item_rect.left},{item_rect.top})"
        print(f"[{index}] {text}{where}")

    if args.list or not args.item:
        return 0

    target = next((item for item in items if args.item in item[1]), None)
    if target is None:
        print(f"未找到菜单项 {args.item!r}")
        return 1

    index, text, item_rect = target
    if item_rect is None:
        print(f"菜单项 {text!r} 没有可用坐标")
        return 1
    cx = (item_rect.left + item_rect.right) // 2
    cy = (item_rect.top + item_rect.bottom) // 2
    print(f"点击 [{index}] {text} @ ({cx},{cy})")
    click(cx, cy)
    return 0


if __name__ == "__main__":
    sys.exit(main())
