"""临时诊断：验证从桌面/资源管理器启动时能否移动鼠标。"""

import ctypes
import time
from ctypes import wintypes

user32 = ctypes.windll.user32
# 让坐标与 2880x1920 的高分屏物理像素一致
try:
    user32.SetProcessDPIAware()
except Exception:
    pass

before = wintypes.POINT()
user32.GetCursorPos(ctypes.byref(before))
ok = user32.SetCursorPos(before.x + 40, before.y + 40)
time.sleep(0.3)
after = wintypes.POINT()
user32.GetCursorPos(ctypes.byref(after))
user32.SetCursorPos(before.x, before.y)

result = (
    f"before={before.x},{before.y}\n"
    f"SetCursorPos={ok}\n"
    f"after={after.x},{after.y}\n"
    f"moved={after.x != before.x or after.y != before.y}\n"
)
with open("mouse_test_result.txt", "w", encoding="utf-8") as f:
    f.write(result)
print(result)
print("如果鼠标刚才动了 40 像素，说明从桌面启动可以控制鼠标。")
time.sleep(2)
