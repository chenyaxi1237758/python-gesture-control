# 摄像头手势虚拟鼠标

一个可以直接运行的 Python 课程设计项目：用电脑摄像头识别手部关键点，在不接触鼠标的情况下控制光标、单击、右键和滚轮。

技术栈：**Python 3.11 + OpenCV + MediaPipe Hands + PyAutoGUI + NumPy**。

---

## 1. 功能清单

| 功能 | 操作方式 |
| --- | --- |
| 鼠标移动 | 食指指尖在画面有效区域内移动 |
| 左键单击 | 拇指指尖与食指指尖捏合一次 |
| 左键双击 | 在同一个图标/位置**快速捏合两次**（约 0.2～0.4 秒内） |
| 右键单击 | 拇指指尖与中指指尖捏合 |
| 滚轮 | 食指和中指伸直、无名指和小指弯曲，两指一起上下滑动 |
| 退出 | 普通模式按 `q` 或 `Esc`；隐藏预览模式按 `Ctrl+Alt+Q` |
| 紧急停止 | 把鼠标快速甩到屏幕左上角（PyAutoGUI FAILSAFE） |

程序会实时显示：

- 摄像头画面和 21 个手部关键点骨架；
- 当前模式（MOVE / LEFT PINCH / RIGHT PINCH / SCROLL）；
- 食指、拇指、中指指尖高亮；
- 有效映射区域；
- FPS、左右捏合距离比例、操作提示。

> OpenCV 内置的 `putText` 不支持中文字体，所以摄像头画面上的 HUD 使用英文；控制台提示、代码注释和本文档都是中文。

---

## 2. 运行环境

- Windows 10 / Windows 11
- Python **3.11**（重要：MediaPipe 0.10.21 没有 Python 3.14 的安装包）
- 可用摄像头
- 普通用户权限即可；如果要控制以管理员身份运行的窗口，本程序也需要以管理员身份运行

本项目已在当前电脑上完成依赖安装，并实际打开摄像头运行通过。

---

## 3. 最快运行方式

### 方式 A：双击 `run.bat`

直接双击项目根目录的 **`run.bat`**。它会使用项目内的 `.venv` 启动 `main.py`。

如果想让摄像头预览保留，但又不想让它挡住鼠标点击，双击 **`run_through.bat`**：

- 预览窗口仍然可见；
- 鼠标点击会穿透预览，落到后面的桌面/应用上；
- 适合一边看手部骨架，一边操作 WPS、浏览器等窗口；
- 按 `Ctrl+Alt+M` 可以最小化/恢复预览（穿透窗口无法用鼠标点标题栏）。

如果完全不想看到摄像头窗口，双击 **`run_hidden.bat`**：

- 摄像头仍在后台工作，但桌面上没有预览窗口；
- 控制台也可以最小化；
- 按 **`Ctrl+Alt+Q`** 退出（全局快捷键，任何窗口获得焦点时都有效）。

### 方式 B：PyCharm 中运行

1. 用 PyCharm 打开项目根目录（包含 `main.py` 的文件夹）。
2. 打开 `Settings` → `Project` → `Python Interpreter`。
3. 选择 `Add Interpreter` → `Add Local Interpreter` → `Existing`。
4. 解释器路径选择：

   ```text
   <项目目录>\.venv\Scripts\python.exe
   ```

5. 右键 `main.py` → `Run 'main'`。
   - 项目已经带有 `.run/main.run.xml` 运行配置，也可以直接在右上角运行配置下拉框选择 `main`。

### 方式 C：命令行

```bat
cd /d <项目目录>
.venv\Scripts\activate
python main.py
```

常用参数：

```bat
python main.py --camera 1          # 默认摄像头打不开时换一个编号
python main.py --dry-run           # 只识别手势，不操作真实鼠标（演示/调试很安全）
python main.py --no-window         # 后台运行，不显示摄像头预览；Ctrl+Alt+Q 退出
python main.py --click-through     # 保留预览，但让鼠标点击穿透预览窗口
python main.py --no-mirror         # 关闭镜像画面
python main.py --width 800 --height 600
```

> 提示：第一次运行如果弹出 Windows 摄像头权限提示，请选择“允许”。

---

## 4. 使用说明

1. 启动后，把手放到摄像头前，保持手掌完整出现在画面中。
2. 只伸出食指，在画面中间的 **ACTIVE AREA** 区域内移动，鼠标会跟着指尖移动。
   - 画面四周预留了边距，所以手不用伸到画面最边缘就能碰到屏幕四角。
3. 拇指和食指指尖靠近，听到“捏合”状态后单击左键。
   - 捏住期间光标会冻结，避免点击时光标乱跑。
   - 一次捏合只点击一次，必须松开后才能点第二次。
4. 拇指和中指指尖靠近，单击右键。
5. 伸出食指和中指（无名指、小指弯曲），上下移动：
   - 进入 `SCROLL` 模式后光标冻结，两指向上滑 = 向上滚，向下滑 = 向下滚。
6. 按 `q` / `Esc`，或关闭 OpenCV 窗口退出。

> 测试点击时，先把光标移到**摄像头预览窗口以外**的桌面或应用窗口上。预览窗口本身也是一个普通窗口，光标停在它上面时，点击会被它接收，看起来就像“点击没反应”。

### 手势示意

```text
   食指移动                    左键                        右键
      ↑                     拇指 + 食指                 拇指 + 中指
   ┌─────┐                    ○                           ○
   │  ●  │                   / \                         /
   │     │                  ●   ●                       ●
   └─────┘

              滚动：食指 + 中指伸出，无名指和小指弯曲
                        ↕ 上下移动
```

---

## 5. 实现原理

### 5.1 处理流程

```text
摄像头读取一帧
      ↓
镜像翻转（默认）
      ↓
MediaPipe Hands 检测 21 个手部关键点
      ↓
GestureEngine 手势状态机
      ↓
┌───────────────┬────────────────┬─────────────────┐
│ 移动模式       │ 捏合模式        │ 滚动模式         │
│ 指尖坐标映射    │ 产生一次点击    │ 两指位移累积      │
│ One Euro 平滑  │ 光标冻结        │ 光标冻结          │
└───────────────┴────────────────┴─────────────────┘
      ↓
PyAutoGUI 操作鼠标
      ↓
OpenCV 绘制骨架、HUD 和提示
```

### 5.2 指尖到屏幕的映射

只使用画面中间的有效区域，避免用户够不到屏幕边缘：

```text
nx = (x - margin_x) / (1 - 2 * margin_x)
ny = (y - margin_y) / (1 - 2 * margin_y)

screen_x = padding + nx * (screen_width  - 1 - 2 * padding)
screen_y = padding + ny * (screen_height - 1 - 2 * padding)
```

`nx`、`ny` 会被限制在 `[0, 1]`，因此手移出有效区域也不会让光标跑到屏幕外。

### 5.3 One Euro Filter 平滑防抖

普通 EMA 的“稳”和“跟手”是矛盾的。One Euro Filter 会根据移动速度动态调整截止频率：

- 手静止或慢速移动时，速度小 → 强滤波 → 光标稳定；
- 手快速移动时，速度大 → 弱滤波 → 延迟小、跟手；
- 另外设置 `cursor_dead_zone_px`，小于 0.8 像素的变化不发送给鼠标。

核心参数在 `gesture_mouse/config.py`：

```python
one_euro_min_cutoff = 1.2
one_euro_beta = 0.01
one_euro_d_cutoff = 1.0
```

### 5.4 捏合点击

拇指与食指的距离除以手掌尺寸，得到归一化距离：

```text
ratio = distance(thumb_tip, index_tip) / palm_size
```

- `ratio < 0.40`：认为捏住；
- `ratio > 0.62`：认为松开。

两个阈值不同，形成**迟滞（hysteresis）**，可以防止手指在阈值附近抖动导致连点。程序还要求：

- 一次捏合只触发一次点击；
- 两次点击至少间隔 0.45 秒；
- 刚检测到手的第一帧只恢复状态，不点击；
- 如果左右两个捏合距离太接近，则不做判定，避免误触。

### 5.5 两指滚动

进入滚动模式需要同时满足：

1. 食指和中指伸直；
2. 无名指和小指弯曲；
3. 拇指离食指和中指都足够远（说明不是在捏合）。

滚动位置先做低通，再按 `scroll_step_px = 22` 像素累积成一格。累计器还带反向清零和静止衰减，减少关键点抖动造成的“自己滚动”。

---

## 6. 项目结构

```text
camera_gesture_mouse/
├── main.py                     # 程序入口：摄像头循环、模式调度、退出处理
├── gesture_mouse/
│   ├── config.py               # 所有可调参数集中在这里
│   ├── models.py               # HandData 数据结构
│   ├── coordinates.py          # 摄像头坐标 -> 屏幕坐标
│   ├── smoothing.py            # One Euro Filter
│   ├── hand_tracker.py         # MediaPipe 封装：检测 + 画骨架
│   ├── gestures.py             # 手势状态机：移动/左键/右键/滚动
│   ├── scroll.py               # 滚动累积器
│   ├── mouse_controller.py     # PyAutoGUI 封装，支持 dry-run
│   └── overlay.py              # OpenCV HUD、准星、提示、高亮
├── .run/main.run.xml           # PyCharm 运行配置
├── tests/                      # 28 个单元/冒烟测试
├── requirements.txt            # 直接依赖
├── requirements-lock.txt       # 完整锁定依赖（安装脚本使用）
├── install.bat                 # 一键创建虚拟环境并安装依赖
├── run.bat                     # 带摄像头预览运行
├── run_hidden.bat              # 后台运行，不显示摄像头预览
├── run_through.bat             # 保留预览，但鼠标点击可穿透
└── README.md
```

---

## 7. 依赖安装（项目已装好，通常不需要执行）

项目自带 `.venv`，直接运行即可。如果换电脑或误删 `.venv`：

1. 安装 Python 3.11；
2. 双击 **`install.bat`**。

`install.bat` 做了三件事：

1. 用 Python 3.11 创建 `.venv`；
2. 把 pip 临时目录设到项目内，避免部分 Windows 用户“系统临时目录不可写”导致 pip 卡死；
3. 使用 `requirements-lock.txt` 安装完整的 29 个锁定版本。

> 为什么安装脚本使用 `--no-deps`？
>
> MediaPipe 0.10.21 的包元数据声明了 `jax` / `jaxlib`，但本项目使用的
> `mediapipe.python.solutions.hands` 并不需要它们。正常解析依赖时，pip 会在
> jax 与 `numpy<2` 之间反复回溯，下载量也很大。因此安装脚本安装完整的
> `requirements-lock.txt`，并用 `--no-deps` 跳过这套无用依赖。

主要版本：

```text
mediapipe==0.10.21
opencv-contrib-python==4.11.0.86
numpy==1.26.4
PyAutoGUI==0.9.54
matplotlib==3.9.2
```

---

## 8. 运行测试

```bat
.venv\Scripts\python.exe -m unittest discover -s tests -v
```

测试覆盖：

- 坐标映射和边界裁剪；
- One Euro Filter 的静止抑抖、快速跟随、重置；
- 左键/右键只点击一次、冷却、首次不点击、手丢失复位；
- 滚动进入/退出、向上/向下滚动；
- OpenCV 叠加层冒烟测试；
- dry-run 不操作真实鼠标。

---

## 9. 可调参数

修改 `gesture_mouse/config.py` 后重新运行即可。

| 参数 | 默认值 | 作用 |
| --- | --- | --- |
| `active_margin_x` | 0.16 | 左右有效区域边距；越小越容易够到屏幕边缘，越大越灵敏 |
| `active_margin_y` | 0.14 | 上下有效区域边距 |
| `one_euro_min_cutoff` | 1.2 | 越小越稳、越慢 |
| `one_euro_beta` | 0.01 | 越大快速移动越跟手 |
| `cursor_dead_zone_px` | 0.8 | 小于该像素的位移不发送 |
| `pinch_on_ratio` | 0.40 | 捏合触发阈值，手小/手大可以适当调 |
| `pinch_off_ratio` | 0.62 | 捏合松开阈值，必须大于触发阈值 |
| `click_cooldown_s` | 0.22 | 两次点击的最小间隔；快速捏两次可触发系统双击 |
| `scroll_step_px` | 22 | 手指移动多少像素滚动一格 |
| `scroll_thumb_open_ratio` | 0.52 | 进入滚动模式时拇指要离两指多远 |
| `model_complexity` | 1 | MediaPipe 模型复杂度；0 更快，1 更准 |

---

## 10. 常见问题

**不想看到摄像头预览 / 预览挡住点击 / 最小化后手势失效**

- 想保留预览但不想挡点击：使用 `run_through.bat`；
- 完全不想看到预览：使用 `run_hidden.bat` 或 `python main.py --no-window`；
- 隐藏模式下按 `Ctrl+Alt+Q` 退出；
- 最小化窗口后，程序会跳过 `imshow` / `waitKey` / HUD 绘制，只继续做识别和鼠标控制；
- 最小化后控制台应打印“已跳过显示刷新，识别和鼠标控制继续运行”，并每秒输出 `[STATUS]`；
- 如果此时仍不动，先看 `[STATUS]` 里是 `hand=NO` 还是 `hand=YES`，再判断是手没进画面还是鼠标控制权限问题。

**摄像头打不开 / 黑屏**

- 关闭正在占用摄像头的软件（视频会议、相机、浏览器网页等）；
- 检查 Windows 设置 → 隐私和安全性 → 摄像头，允许桌面应用访问；
- 尝试 `python main.py --camera 1`；
- 某些外接摄像头需要先插好再启动程序。

**FPS 偏低**

- 手势识别速度受 CPU 和光照影响；
- 调低分辨率：`python main.py --width 640 --height 480`；
- 把 `model_complexity` 改为 `0`；
- 保证手部光线充足，背景不要太杂乱。

**光标位置偏了 / 不到屏幕边缘**

- 本程序已调用 Windows DPI 感知接口，正常情况下高分屏也能对齐；
- 只映射主显示器，多显示器扩展屏不在支持范围内；
- 检查是否修改过 `active_margin_x/y`。

**点击太灵敏 / 点不出来**

- 点击太灵敏：调小 `pinch_on_ratio`（例如 0.32），同时把 `pinch_off_ratio` 调到 0.52 左右；
- 点不出来：调大 `pinch_on_ratio`（例如 0.45），并把拇指和食指指尖真正碰到；
- 注意捏合的是“指尖”，不是指关节。

**滚轮不触发**

- 必须同时满足：食指和中指伸直、无名指和小指弯曲、拇指远离这两根手指；
- 两指上下移动幅度要超过约 22 像素；
- 进入滚动模式后光标会冻结，这是正常设计。

**MediaPipe 导入失败**

- 确认 PyCharm 用的解释器是 `.venv\Scripts\python.exe`，而不是 Python 3.14；
- 重新双击 `install.bat`。

**控制不了某些窗口**

- Windows 的 UAC 安全桌面、以管理员身份运行的窗口，普通权限程序无法控制；
- 如有需要，用管理员身份启动 PyCharm 或 `run.bat`。

**控制台出现 TensorFlow Lite / XNNPACK 日志**

- 这是 MediaPipe 的正常日志，不影响功能，可以忽略。

---

## 11. 已知限制

- 只控制主显示器；
- 当前只实现单击，没有实现拖拽、双击和连续滚动加速；
- 滚动需要保持特定手势，手部遮挡或光线不足时识别会不稳定；
- 摄像头视角、坐姿和手部尺寸会影响阈值，必要时按第 9 节微调。

---

## 12. 课堂演示建议

1. 先运行 `python main.py --dry-run`，展示骨架、HUD 和三种手势状态，不会误操作电脑；
2. 再正常运行，演示“食指移动 → 捏合左键 → 捏合右键 → 两指滚动 → q 退出”；
3. 讲解三个关键点：
   - 关键点坐标如何映射到屏幕；
   - One Euro Filter 如何同时解决抖动和延迟；
   - 捏合阈值为什么要用“按下/松开”双阈值和手掌尺寸归一化。
