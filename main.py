"""摄像头手势虚拟鼠标 —— 程序入口。

运行：
    python main.py

操作：
    * 食指指尖移动  -> 鼠标移动
    * 拇指 + 食指捏合 -> 左键单击
    * 拇指 + 中指捏合 -> 右键单击
    * 食指 + 中指伸直（无名指、小指弯曲），上下移动 -> 滚轮
    * q / Esc -> 退出
"""

from __future__ import annotations

import os

# 减少 TensorFlow / MediaPipe 的无关日志，必须放在导入 mediapipe 之前。
os.environ.setdefault("GLOG_minloglevel", "2")
os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")

import argparse
import ctypes
import dataclasses
import math
import sys
import time
from pathlib import Path

import cv2

from gesture_mouse.config import AppConfig
from gesture_mouse.coordinates import map_to_screen
from gesture_mouse.gestures import GestureEngine
from gesture_mouse.hand_tracker import HandTracker
from gesture_mouse.mouse_controller import MouseController, print_platform_hint
from gesture_mouse.overlay import draw_ui
from gesture_mouse.scroll import ScrollAccumulator
from gesture_mouse.smoothing import OneEuroFilter2D

def _ensure_stdio() -> None:
    """pythonw.exe 没有控制台，stdout/stderr 为 None；统一写到日志文件。"""
    if sys.stdout is not None and sys.stderr is not None:
        return
    log_path = Path(__file__).resolve().parent / "gesture_mouse.log"
    try:
        log_file = open(log_path, "a", encoding="utf-8", buffering=1)
    except OSError:
        return
    if sys.stdout is None:
        sys.stdout = log_file
    if sys.stderr is None:
        sys.stderr = log_file
    print(f"\n===== {time.strftime('%Y-%m-%d %H:%M:%S')} =====", file=log_file)
    log_file.flush()


_ensure_stdio()

WINDOW_NAME = "Gesture Mouse - Camera"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="用摄像头和手势控制鼠标（Python + OpenCV + MediaPipe + PyAutoGUI）",
    )
    parser.add_argument("--camera", type=int, default=0, help="摄像头编号，默认 0；打不开可试 1")
    parser.add_argument("--width", type=int, default=AppConfig.frame_width, help="摄像头画面宽度")
    parser.add_argument("--height", type=int, default=AppConfig.frame_height, help="摄像头画面高度")
    parser.add_argument("--no-mirror", action="store_true", help="关闭画面镜像（默认镜像，符合照镜子的直觉）")
    parser.add_argument("--dry-run", action="store_true", help="调试模式：只显示画面，不操作真实鼠标")
    parser.add_argument(
        "--max-frames",
        type=int,
        default=0,
        help="只运行指定帧数后退出，0 表示不限制（调试用）",
    )
    parser.add_argument(
        "--no-window",
        action="store_true",
        help="隐藏摄像头预览并在后台运行；按 Ctrl+Alt+Q 退出",
    )
    parser.add_argument(
        "--click-through",
        action="store_true",
        help="保留摄像头预览，但让鼠标点击穿透预览窗口，能操作后面的所有窗口",
    )
    parser.add_argument(
        "--snapshot",
        type=str,
        default="",
        help="退出前把最后一帧保存为图片（调试用）",
    )
    return parser.parse_args()


def build_config(args: argparse.Namespace) -> AppConfig:
    config = dataclasses.replace(
        AppConfig(),
        camera_index=args.camera,
        frame_width=args.width,
        frame_height=args.height,
        mirror=not args.no_mirror,
    )
    config.validate()
    return config


def enable_dpi_awareness() -> None:
    """Windows 高分屏下让 PyAutoGUI 获取真实像素尺寸，避免光标位置偏移。"""
    if sys.platform != "win32":
        return
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def quit_hotkey_down() -> bool:
    """检测全局快捷键 Ctrl+Alt+Q。

    使用 GetAsyncKeyState 而不是 OpenCV 的按键读取，这样即使摄像头窗口
    被隐藏、控制台最小化、当前焦点在浏览器里，也能退出程序。
    """
    if sys.platform != "win32":
        return False
    user32 = ctypes.windll.user32
    ctrl = bool(user32.GetAsyncKeyState(0x11) & 0x8000)  # VK_CONTROL
    alt = bool(user32.GetAsyncKeyState(0x12) & 0x8000)  # VK_MENU
    q_key = bool(user32.GetAsyncKeyState(0x51) & 0x8000)  # Q
    return ctrl and alt and q_key


def minimize_hotkey_down() -> bool:
    """检测全局快捷键 Ctrl+Alt+M（最小化/恢复摄像头预览）。"""
    if sys.platform != "win32":
        return False
    user32 = ctypes.windll.user32
    ctrl = bool(user32.GetAsyncKeyState(0x11) & 0x8000)
    alt = bool(user32.GetAsyncKeyState(0x12) & 0x8000)
    m_key = bool(user32.GetAsyncKeyState(0x4D) & 0x8000)  # M
    return ctrl and alt and m_key


def toggle_preview_minimize() -> None:
    """通过全局快捷键最小化/恢复预览，解决鼠标穿透后标题栏点不到的问题。"""
    if sys.platform != "win32":
        return
    user32 = ctypes.windll.user32
    hwnd = user32.FindWindowW(None, WINDOW_NAME)
    if not hwnd:
        return
    if user32.IsIconic(hwnd):
        user32.ShowWindow(hwnd, 9)  # SW_RESTORE
        print("已恢复摄像头预览")
    else:
        user32.ShowWindow(hwnd, 6)  # SW_MINIMIZE
        print("已最小化摄像头预览，识别和鼠标控制继续；Ctrl+Alt+M 恢复")


def play_click_sound(button: str) -> None:
    """点击时给一个短提示音，方便确认手势是否真的触发了点击。"""
    if sys.platform != "win32":
        return
    try:
        import winsound

        winsound.Beep(1200 if button == "left" else 800, 60)
    except Exception:
        pass


def enable_click_through(window_name: str) -> bool:
    """让 OpenCV 预览窗口鼠标穿透（仅 Windows）。

    这样预览仍然可见，但鼠标点击会落到底下的桌面/应用窗口，
    不会再被摄像头窗口拦截。
    """
    if sys.platform != "win32":
        return False
    try:
        user32 = ctypes.windll.user32
        hwnd = user32.FindWindowW(None, window_name)
        if not hwnd:
            return False

        GWL_EXSTYLE = -20
        WS_EX_LAYERED = 0x00080000
        WS_EX_TRANSPARENT = 0x00000020
        LWA_ALPHA = 0x00000002

        style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
        new_style = style | WS_EX_LAYERED | WS_EX_TRANSPARENT
        if not user32.SetWindowLongW(hwnd, GWL_EXSTYLE, new_style):
            # 返回 0 也可能表示原样式就是 0，继续设置透明度试试。
            pass
        user32.SetLayeredWindowAttributes(hwnd, 0, 255, LWA_ALPHA)
        return True
    except Exception:
        return False


def open_camera(config: AppConfig):
    """打开摄像头，优先 DirectShow，失败后回退到 OpenCV 默认后端。"""
    cap = cv2.VideoCapture(config.camera_index, cv2.CAP_DSHOW)
    if not cap.isOpened():
        cap.release()
        cap = cv2.VideoCapture(config.camera_index)

    if not cap.isOpened():
        cap.release()
        raise RuntimeError(
            f"无法打开摄像头 {config.camera_index}。\n"
            "请检查：摄像头是否被其它软件占用、Windows 是否允许应用访问摄像头、"
            "或尝试 --camera 1。"
        )

    cap.set(cv2.CAP_PROP_FRAME_WIDTH, config.frame_width)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, config.frame_height)
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

    # 某些摄像头前几帧是黑的，先预热。
    got_frame = False
    for _ in range(8):
        ok, frame = cap.read()
        if ok and frame is not None and frame.size > 0:
            got_frame = True
            break
        time.sleep(0.03)

    if not got_frame:
        cap.release()
        raise RuntimeError("摄像头已打开，但读不到画面。请关闭占用摄像头的软件后重试。")

    actual_w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    actual_h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    print(f"摄像头 {config.camera_index} 已打开：{actual_w}x{actual_h}")
    return cap


def save_image(path: str, frame) -> None:
    """支持中文路径的图片保存。cv2.imwrite 在 Windows 下对中文路径不友好。"""
    p = Path(path).expanduser()
    if not p.suffix:
        p = p.with_suffix(".png")
    p.parent.mkdir(parents=True, exist_ok=True)
    ok, encoded = cv2.imencode(p.suffix, frame)
    if not ok:
        raise RuntimeError(f"图片编码失败：{p}")
    encoded.tofile(str(p))
    print(f"最后一帧已保存：{p}")


def run(config: AppConfig, args: argparse.Namespace) -> int:
    cap = open_camera(config)
    try:
        tracker = HandTracker(config)
    except Exception:
        cap.release()
        raise

    try:
        mouse = MouseController(dry_run=args.dry_run)
    except Exception:
        tracker.close()
        cap.release()
        raise

    engine = GestureEngine(config)
    smoother = OneEuroFilter2D(
        min_cutoff=config.one_euro_min_cutoff,
        beta=config.one_euro_beta,
        d_cutoff=config.one_euro_d_cutoff,
    )
    scroll = ScrollAccumulator(config)

    screen_w, screen_h = mouse.screen_width, mouse.screen_height
    print()
    print("=" * 60)
    print("手势虚拟鼠标已启动")
    print("  食指指尖移动        -> 移动鼠标")
    print("  拇指 + 食指捏合      -> 左键单击")
    print("  拇指 + 中指捏合      -> 右键单击")
    print("  食指 + 中指上下滑动  -> 滚轮（此时光标冻结）")
    print("  q / Esc             -> 退出")
    print("  紧急停止：把鼠标猛甩到屏幕左上角（PyAutoGUI FAILSAFE）")
    if args.no_window:
        print("  隐藏预览模式：按 Ctrl+Alt+Q 退出")
    else:
        print("  隐藏预览/后台运行：双击 run_hidden.bat")
        print("  最小化/恢复摄像头预览：Ctrl+Alt+M")
        if args.click_through:
            print("  预览窗口鼠标穿透：可以直接点击窗口后面的应用")
    print("=" * 60)
    print("提示：点击会发送到“鼠标指针所在的窗口”。测试时请先把指针")
    print("      移出摄像头预览窗口，并指向开始菜单、记事本或文件图标。")
    if not mouse.input_ok:
        print()
        print("[!] 鼠标注入自检未通过：程序仍会尝试控制鼠标；")
        print("    如果光标完全不动，请右键桌面快捷方式，选择“以管理员身份运行”。")
    print()

    if not args.no_window:
        # 使用可缩放窗口：高 DPI 屏幕上 960x540 物理像素看起来偏小，可以手动拉大。
        cv2.namedWindow(WINDOW_NAME, cv2.WINDOW_NORMAL)
        cv2.resizeWindow(WINDOW_NAME, config.frame_width, config.frame_height)
        # 确保预览窗口不是“总在最前”，否则会遮住并拦截桌面点击。
        try:
            cv2.setWindowProperty(WINDOW_NAME, cv2.WND_PROP_TOPMOST, 0)
        except cv2.error:
            pass

    fps = 0.0
    last_loop_time: float | None = None
    last_hand_seen = time.perf_counter()
    reset_after_lost = False
    last_sent: tuple[float, float] | None = None
    prev_scroll_mode = False
    flash_text: str | None = None
    flash_until = 0.0
    frame_count = 0
    read_failures = 0
    exit_reason = "正常退出"
    frame = None
    hotkey_was_down = False
    minimize_hotkey_was_down = False
    last_status_time = time.perf_counter()
    click_through_applied = False
    preview_minimized = False

    try:
        while True:
            hotkey_is_down = quit_hotkey_down()
            if hotkey_is_down and not hotkey_was_down:
                exit_reason = "Ctrl+Alt+Q"
                break
            hotkey_was_down = hotkey_is_down

            min_hotkey_is_down = minimize_hotkey_down()
            if min_hotkey_is_down and not minimize_hotkey_was_down and not args.no_window:
                toggle_preview_minimize()
            minimize_hotkey_was_down = min_hotkey_is_down

            ok, frame = cap.read()
            if not ok or frame is None or frame.size == 0:
                read_failures += 1
                if read_failures >= 15:
                    print("连续读取摄像头失败，程序退出。", file=sys.stderr)
                    exit_reason = "摄像头读取失败"
                    break
                time.sleep(0.02)
                continue
            read_failures = 0

            if config.mirror:
                frame = cv2.flip(frame, 1)

            now = time.perf_counter()
            if last_loop_time is not None:
                dt = now - last_loop_time
                if dt > 0:
                    inst_fps = 1.0 / dt
                    fps = inst_fps if fps <= 0.0 else fps * 0.9 + inst_fps * 0.1
            last_loop_time = now

            hand = tracker.process(frame)
            if hand is not None:
                # 画出完整的 21 个关键点和手部骨架。
                tracker.draw(frame, hand)
            state = engine.update(hand, now)

            if hand is not None:
                last_hand_seen = now
                reset_after_lost = False
            elif not reset_after_lost and now - last_hand_seen > config.hand_lost_reset_s:
                # 手离开画面一段时间：重置平滑器和光标记录，避免回来时“飞过去”。
                smoother.reset()
                last_sent = None
                reset_after_lost = True

            # 进入/离开滚动模式时重置平滑器，光标恢复时直接跟手，不拖影。
            if state.scroll_mode != prev_scroll_mode:
                smoother.reset()
                last_sent = None
                prev_scroll_mode = state.scroll_mode

            # 1) 移动光标：只有在移动模式才更新，捏合/滚动时冻结光标。
            if (
                hand is not None
                and state.index_extended
                and state.pinch is None
                and not state.scroll_mode
                and state.index_tip is not None
            ):
                raw_x, raw_y = map_to_screen(
                    state.index_tip[0],
                    state.index_tip[1],
                    config.active_margin_x,
                    config.active_margin_y,
                    screen_w,
                    screen_h,
                    config.screen_padding_px,
                )
                sx, sy = smoother.filter(raw_x, raw_y, now)
                if last_sent is None:
                    mouse.move_to(sx, sy)
                    last_sent = (sx, sy)
                elif math.hypot(sx - last_sent[0], sy - last_sent[1]) >= config.cursor_dead_zone_px:
                    mouse.move_to(sx, sy)
                    last_sent = (sx, sy)

            # 2) 捏合点击：状态机保证一次捏合只点击一次。
            if state.click is not None:
                target_title = mouse.window_under_cursor
                mouse.click(state.click)
                play_click_sound(state.click)
                # 控制台也打印一次，方便确认“识别到了点击”还是“点击没落到目标窗口”。
                print(
                    f"[CLICK] {state.click.upper()} at {mouse.position} "
                    f"target={target_title!r}"
                )
                flash_text = f"{state.click.upper()} CLICK"
                flash_until = now + 0.45

            # 3) 滚动：两根手指的位移累积成滚轮格数。
            scroll_units = scroll.update(
                state.scroll_mode,
                state.scroll_mid_y,
                frame.shape[0],
            )
            if scroll_units:
                mouse.scroll(scroll_units)
                flash_text = "SCROLL UP" if scroll_units > 0 else "SCROLL DOWN"
                flash_until = now + 0.30

            # 隐藏预览或最小化后没有画面可看，每秒输出一次状态，
            # 便于判断手有没有被识别、光标坐标有没有更新。
            if (args.no_window or preview_minimized) and now - last_status_time >= 1.0:
                last_status_time = now
                print(
                    f"[STATUS] hand={'YES' if hand is not None else 'NO '} "
                    f"mode={state.mode_label:<12} "
                    f"cursor={mouse.position} "
                    f"L={state.left_pinch_ratio:.2f} R={state.right_pinch_ratio:.2f} "
                    f"fps={fps:.1f}",
                    flush=True,
                )

            # 先把窗口状态与“识别/控制”解耦：
            # 最小化时完全不调用 imshow/waitKey/draw_ui，避免 HighGUI 影响主循环。
            window_minimized = False
            if not args.no_window:
                if sys.platform == "win32":
                    hwnd = ctypes.windll.user32.FindWindowW(None, WINDOW_NAME)
                    if not hwnd:
                        exit_reason = "窗口已关闭"
                        break
                    window_minimized = bool(ctypes.windll.user32.IsIconic(hwnd))
                    if window_minimized and not preview_minimized:
                        print("预览已最小化：已跳过显示刷新，识别和鼠标控制继续运行")
                    preview_minimized = window_minimized

            # 只有窗口可见时才绘制 HUD 并刷新画面；后台/最小化时只做识别和控制。
            if (not args.no_window and not window_minimized) or args.snapshot:
                draw_ui(
                    frame,
                    hand,
                    state,
                    config,
                    fps,
                    args.dry_run,
                    flash_text,
                    flash_until,
                    now,
                )

            if not args.no_window:
                if window_minimized:
                    # 让出 CPU，但不要调用任何 OpenCV 窗口函数。
                    time.sleep(0.005)
                else:
                    cv2.imshow(WINDOW_NAME, frame)
                    if args.click_through and not click_through_applied:
                        click_through_applied = enable_click_through(WINDOW_NAME)
                        if click_through_applied:
                            print("[INFO] 摄像头预览已开启鼠标穿透")
                        else:
                            print("[WARN] 鼠标穿透开启失败，请使用隐藏预览模式")
                    key = cv2.waitKey(1) & 0xFF
                    if key in (ord("q"), 27):
                        exit_reason = "用户退出"
                        break
                    if sys.platform != "win32":
                        try:
                            window_visible = cv2.getWindowProperty(
                                WINDOW_NAME, cv2.WND_PROP_VISIBLE
                            )
                        except cv2.error:
                            window_visible = 0
                        if window_visible < 1:
                            exit_reason = "窗口已关闭"
                            break

            frame_count += 1
            if args.max_frames > 0 and frame_count >= args.max_frames:
                exit_reason = "达到 max-frames"
                break

    except mouse.FailSafeException:
        print("\n已触发 PyAutoGUI 紧急停止（鼠标移动到左上角）。", file=sys.stderr)
        exit_reason = "紧急停止"
    except KeyboardInterrupt:
        print("\n收到 Ctrl+C，退出。")
        exit_reason = "用户中断"
    finally:
        if args.snapshot and frame is not None:
            try:
                save_image(args.snapshot, frame)
            except Exception as exc:
                print(f"保存截图失败：{exc}", file=sys.stderr)
        cap.release()
        tracker.close()
        if not args.no_window:
            cv2.destroyAllWindows()

    print(f"程序结束：{exit_reason}，共处理 {frame_count} 帧。")
    return 0


def acquire_single_instance():
    """Windows 单实例锁，防止重复双击导致多个程序抢占摄像头。"""
    if sys.platform != "win32":
        return True, None
    kernel32 = ctypes.windll.kernel32
    handle = kernel32.CreateMutexW(None, False, "Local\\CameraGestureMouse")
    if not handle:
        return True, None
    if kernel32.GetLastError() == 183:  # ERROR_ALREADY_EXISTS
        kernel32.CloseHandle(handle)
        return False, None
    return True, handle


def main() -> int:
    args = parse_args()
    enable_dpi_awareness()
    ok, mutex = acquire_single_instance()
    if not ok:
        print("程序已经在运行，请不要重复启动。")
        print("如果旧窗口关不掉：按 Ctrl+Alt+Q，或在任务管理器中结束 pythonw.exe。")
        return 0
    try:
        config = build_config(args)
        return run(config, args)
    except (RuntimeError, ValueError) as exc:
        print(f"\n[错误] {exc}", file=sys.stderr)
        print_platform_hint()
        return 1
    finally:
        if mutex:
            ctypes.windll.kernel32.CloseHandle(mutex)


if __name__ == "__main__":
    raise SystemExit(main())
