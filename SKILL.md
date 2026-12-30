---
name: google-digital-human
description: >-
  End-to-end Chinese talking-head digital human production using Google AI Pro
  (Flow Nano Banana 3 + Omni 1.2 Flash 720p/1080p upscale + Colab IndexTTS-2
  voice cloning + optional LatentSync-1.6 lip-sync) plus local macOS voice
  recording, gentle loudness normalization, and rsvg-convert SVG Chinese subtitles.
  Explicitly supports two output modes: (1) phrase-pause alignment onto Flow's
  original video (0 extra Colab units, sharpest native teeth/lips), and
  (2) LatentSync-1.6 lip-sync re-rendering (frame-accurate lips and script swaps).
  Use when the user asks to make a digital human / 数字人 / 口播数字人 / 照片开口说话 /
  克隆声音对口型 / 搭配四 with Google Flow and Colab.
---

# Google 会员中文数字人制作（Flow + Colab）

用 **Google AI Pro 会员**（Flow + Colab）配合本地 `ffmpeg` + `rsvg-convert` 零额外付费接口做出**中文真人口播数字人短视频**。

> **供人阅读的完整指南**：[docs/Google会员数字人制作指南.md](./docs/Google会员数字人制作指南.md)
> **提示词模板库**：[references/prompts.md](./references/prompts.md)
> **复用脚本**：[scripts/align_audio_and_subtitles.py](./scripts/align_audio_and_subtitles.py) · [scripts/colab_indextts2_latentsync.py](./scripts/colab_indextts2_latentsync.py)

## 一、前置检查

1. 本地工具：`ffmpeg`、`ffprobe`、`rsvg-convert`、`uv`、`colab`（可选，抢卡失败时改用 `ego-browser` 走 Colab 网页端）。
2. 配额检查（只读、零消耗）：
   ```bash
   colab usage
   colab sessions
   ```
3. Flow 侧遵守 `antigravity-flow` 规则：通过内置 `browser` 子代理打开 `https://flow.google.com/`，默认 `checkpoint` 模式——**凡是消耗 Flow 点数（`>0`）前必须报实时点数让用户确认**。

## 二、标准 6 步流程

### Step 1｜准备干净参考原声（本地 macOS）

- 如用户要现场录音，优先用 **`none:0`**（避免 `:0` 报 `audio format is not supported`）并包一层重试循环：
  ```bash
  OUT=ref_voice_raw.wav
  for i in 1 2 3 4; do
    ffmpeg -y -f avfoundation -i "none:0" -t 22 -c:a pcm_s16le -ac 1 -ar 48000 "$OUT" && break
    sleep 0.5
  done
  ```
- 先用 Python 打印每秒 RMS 与峰值并试听，截取**完整无截断的 5–10 秒**参考句子。
- **降噪克制**：若房间底噪已经很低（`rms < 0.002`，约 `-54 dBFS` 以下），**不要上重度 `afftdn=-28`**（会产生金属感）；只切低频 + 响度归一化即可：
  ```bash
  ffmpeg -y -ss <start> -to <end> -i ref_voice_raw.wav \
    -af "highpass=f=70,loudnorm=I=-16:TP=-1.5:LRA=11" \
    -ar 24000 -ac 1 -c:a pcm_s16le ref_voice_clean.wav
  ```

### Step 2｜定妆照（Flow · `0` 点数）

- Built-in `browser` 子代理在 `flow.google.com` 上传本地照片会被沙箱拦截：请用户手动在打开的 Flow 项目里点 **`+ → 上传`** 自拍照后再接管。
- 配置：`模式=图片` · `比例=9:16` · `模型=Nano Banana 3` · `2K` · `思考等级=高` · `x2`（实测 `生成将消耗 0 个点数`）。
- 使用 [references/prompts.md](./references/prompts.md) 中的 JSON 结构化定妆照模板（**闭嘴微微笑、保留真实毛孔去瑕、双手画外、年轻简洁穿搭、无文字/麦/手机**）。出图后先让用户选定首帧。

### Step 3｜Flow 出片并免费超分（`24` 点数）

- 配置：`模式=视频` · `帧` · `9:16` · `Omni 1.2 Flash` · `720p` · `8 秒` · `x1`（**确认实时显示 `24 个点数`** 后再点开始）。
- 中文口播**不要用 `360p` 省点数**（表情、嘴型僵，超分救不回来）；场景/表演用英文写、台词用中文且**不加引号**，末尾强制 `no text, no captions, no subtitles, no watermark, no background music`。
- 台词控制在 **25–30 字**，确保 8 秒内从容说完并留出结尾闭嘴微笑。
- 生成后：在 `更多 → 下载` 中同时下载 **`1080p 已高清重塑`**（实测 `0` 点数）和 **`720p 原始尺寸`** 备份，本地 `ffprobe` 校验分辨率（`1080×1920`、`24fps`）并试听/抽帧检查无烧入字幕与明显瑕疵。

### Step 4｜Colab 申请显卡与 `IndexTTS-2` 克隆声音

- 若只是替换配音，也可以让用户二选一：**火山引擎声音克隆（`<你的音色ID>`）**（省 Colab 折腾）或 **Colab `IndexTTS-2`**（零额外 API 费用）。
- 申请显卡优先级：**`A100` / `G4` / `L4`（不要用 `T4` 跑视频/扩散对口型）**。
  - 若 `colab new` 卡在 `/tun/m/assign` 或返回 `HTTP 503`，立即改用 **`ego-browser` 打开 Colab 网页选 `A100`**（不可用时降级 `L4`），实测比 CLI 轮询快得多。
- 运行环境必须与 Colab 默认 Python `3.13` / CUDA `13` 隔离：使用 **`uv`** 建独立 venv，参考 [scripts/colab_indextts2_latentsync.py](./scripts/colab_indextts2_latentsync.py)。
  - `IndexTTS-2` 关键参数：`IndexTTS2(cfg_path="checkpoints/config.yaml", model_dir="checkpoints", use_fp16=True, use_cuda_kernel=False)`（**不是 `use_bf16`**）。
  - 每次下载与推理前后打印 `df -h /`（`>80%` 立即停止）。实测 `IndexTTS-2` + `LatentSync-1.6` 双环境与权重并存仅 **`48 GB / 236 GB`（21%）**。
- 生成后第一时间把 `indextts2_out.wav` 拉回本地并试听检查无错字、无结巴、音量正常。

### Step 5｜出片方式二选一（核心分流决策）

**绝对禁止**直接把时长短于 Flow 原片的克隆音频用 `ffmpeg -shortest` 硬封装——会截断结尾微笑并导致全片手势、停顿、点头错位。先用 RMS 包络对比 `flow_1080p.mp4` 与克隆音频的开口时间、句间停顿、结束时间，再按场景二选一：

| 维度 | 方式一：分句对齐停顿（默认推荐） | 方式二：重跑 `LatentSync-1.6` 对口型 |
| --- | --- | --- |
| **原理** | 按 Flow 原片 RMS 能量包络，将克隆音频分句切开，用 `atempo` 无变调微调语速并补齐开头静默、句间停顿、结尾留白，直接叠回 Flow 原生 `1080p` 画面 | 先把 Flow 视频转 `25fps`（且音轨先对齐到目标总时长），用 `LatentSync-1.6`（`512×512`、`20 steps`、`DeepCache`）逐帧重画嘴唇，再无损回封原始未压缩克隆音轨 |
| **额外算力** | **`0` 计算单元**（纯本地几秒） | 约 **`2–3` 计算单元**（A100 推理约 `2 分钟`） |
| **画质表现** | **保留 Flow 原生清晰牙齿与唇纹**，无重画发软 | 嘴唇与牙齿边缘放大看略有柔化，手机正常观看自然 |
| **口型精度** | 大开合、点头、手势、停顿全部自然吻合；句内个别闭唇/圆唇音或原片结巴字可能差 `0.1–0.2s` | **帧级严丝合缝**，能彻底修掉 Flow 读错字/结巴（如“做做”） |
| **适用场景** | **同台词竖屏口播**（首选，性价比和画质最好） | **改台词/复用视频底子**、语速差异过大拉不动、或**近景特写严苛口播** |

- **走方式一**：直接运行本地 helper [scripts/align_audio_and_subtitles.py](./scripts/align_audio_and_subtitles.py) 完成 `RMS 对比 → 分句对齐 → 8.00s 输出 → rsvg-convert 压字幕`。
- **走方式二**：
  1. 先把 Flow 视频转 `25fps`（`ffmpeg -r 25 -c:v libx264 -crf 16 -pix_fmt yuv420p`）。
  2. **先对齐音轨总时长到 `8.00s`**（保留完整 `200` 帧，**不要用 `-shortest` 裁掉结尾微笑**）。
  3. 用 `uv` 隔离 Python `3.10` 环境跑 `LatentSync-1.6`（放宽 `mediapipe>=0.10.14,<0.10.22`、移除 `gradio`、传入 **`MPLBACKEND=Agg`**），参考 [scripts/colab_indextts2_latentsync.py](./scripts/colab_indextts2_latentsync.py)。
  4. **无损回封原始音轨**（`-map 0:v:0 -map 1:a:0 -c:v copy -c:a aac -b:a 256k -ar 48000`），避免二次压缩低采样率音轨。
  5. **必须验收**：生成嘴部放大对比拼图（Flow vs LatentSync）+ InsightFace 余弦相似度检查（参考阈值 `mean ≥ 0.90`）。

### Step 6｜压中文字幕、验收与关机收尾

- 本机 `ffmpeg` 未编译 `drawtext`，中文字幕一律用 **SVG（`PingFang SC` / `STHeiti`）→ `rsvg-convert -w 1080 -h 1920` 导出透明 PNG → `ffmpeg overlay`**（原生分辨率渲染，圆角半透明深色底条，放在 `y≈1490` 不遮下巴）。
- **必须用视听检查验收最终 MP4**：确认总时长完整（未裁尾）、字幕与停顿精准对齐、无杂音/爆音/错字。
- **收尾铁律**：拉回所有产物后立刻保存笔记本并 **断开连接并删除运行时**，然后执行：
  ```bash
  colab sessions   # 必须为空
  colab usage      # 记录本次真实消耗计算单元与余额
  ```

## 三、实测踩坑速查表

| 现象 | 原因 | 解决方法 |
| --- | --- | --- |
| `avfoundation :0` 报错 `audio format is not supported` | macOS CoreAudio 输入参数兼容 | 改用 **`none:0`** 并加 3–4 次重试循环 |
| 降噪后声音发闷、有金属感 | 安静房间误用重度 `afftdn=-28` | 只用 `highpass=f=70,loudnorm=I=-16:TP=-1.5:LRA=11` |
| `flow.google.com` 自动上传被拒 | 内置浏览器沙箱限制 | 让用户手动点 `+ → 上传`，Agent 继续接管 |
| `colab new` 长时间挂起或 `503` | `/tun/m/assign` 拥堵 | 改用 `ego-browser` 打开 Colab 网页选 `A100`（不行降级 `L4`） |
| `IndexTTS2` 报 `unexpected keyword argument 'use_bf16'` | v2 与 v2.5 构造参数不同 | v2 用 **`use_fp16=True`**（脚本内用 `inspect.signature` 自适应） |
| `LatentSync` `mediapipe==0.10.11` 找不到版本 | 旧锁版本在 PyPI Python 3.10 下不可解 | 放宽为 `mediapipe>=0.10.14,<0.10.22`，单独先装 `torch==2.5.1+cu121` |
| `insightface` 报 `matplotlib_inline.backend_inline` | 继承了 Colab 内核 `MPLBACKEND` | 子进程显式传 **`MPLBACKEND=Agg`** |
| 成片变短、手势与嘴型错位 | 克隆音轨语速快且用了 `-shortest` | 先分句对齐到原片总时长（`8.00s`），保留完整尾段微笑 |
