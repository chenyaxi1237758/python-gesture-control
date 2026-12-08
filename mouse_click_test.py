"""鼠标点击测试窗口：用手势点击这里，观察计数是否增加。"""

import tkinter as tk

root = tk.Tk()
root.title("Mouse Click Test - 用鼠标或手势点这里")
root.geometry("820x480+1050+650")
root.configure(bg="#1e1e1e")
root.attributes("-topmost", True)

left_count = 0
right_count = 0
double_count = 0

title = tk.Label(
    root,
    text="鼠标点击测试",
    font=("Microsoft YaHei UI", 28, "bold"),
    fg="white",
    bg="#1e1e1e",
)
title.pack(pady=(28, 8))

hint = tk.Label(
    root,
    text="先用真实鼠标点一下，确认计数正常；\n再用手势：拇指+食指=左键，拇指+中指=右键。",
    font=("Microsoft YaHei UI", 15),
    fg="#bdbdbd",
    bg="#1e1e1e",
    justify="center",
)
hint.pack(pady=8)

count_label = tk.Label(
    root,
    text="LEFT: 0    RIGHT: 0    DOUBLE: 0",
    font=("Consolas", 24, "bold"),
    fg="#66e28a",
    bg="#1e1e1e",
)
count_label.pack(pady=18)

status = tk.Label(
    root,
    text="等待点击...",
    font=("Microsoft YaHei UI", 18),
    fg="#ffd166",
    bg="#1e1e1e",
)
status.pack(pady=8)


def refresh(text: str) -> None:
    count_label.config(text=f"LEFT: {left_count}    RIGHT: {right_count}    DOUBLE: {double_count}")
    status.config(text=text)


def on_left(event) -> None:
    global left_count
    left_count += 1
    refresh("收到左键")


def on_right(event) -> None:
    global right_count
    right_count += 1
    refresh("收到右键")


def on_double(event) -> None:
    global double_count
    double_count += 1
    refresh("收到双击")


root.bind("<Button-1>", on_left)
root.bind("<Button-3>", on_right)
root.bind("<Double-Button-1>", on_double)

root.mainloop()
