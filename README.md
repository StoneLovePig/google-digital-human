# google-digital-human

只用一张 **Google AI Pro 会员**（不调任何付费外部 API），配合 **Google Flow** + **Google Colab** + 本地 `ffmpeg` / `rsvg-convert`，端到端制作竖屏中文口播数字人短视频的可复用 Agent Skill。

![Google 会员中文数字人 · 一图速查](./assets/digital_human_cheatsheet.png)

## 实测账单（单条 8s 竖屏测试）

| 项目 | 消耗 | 说明 |
| --- | --- | --- |
| Flow 定妆照（`Nano Banana 3`, `2K`, `9:16`） | `0` 点数 | 多张试穿搭全免费 |
| Flow 出片（`Omni 1.2 Flash`, `720p`, `8s`） | `24` 点数 | 支持免费 `1080p` 高清重塑下载 |
| Colab `A100-SXM4-40GB` | `0` / `3.65` 计算单元 | 方式一零额外算力；含双环境 + 克隆 + 对口型实耗 `3.65` CU |
| 额外付费 API | `$0` | 全程会员额度 + 开源模型 |

## 两种出片方式

- **方式一 · 分句对齐停顿（默认推荐，`0` 额外算力）**
  按 Flow 原片 RMS 能量包络将克隆音频在停顿处切句，用 `atempo` 无变调微调语速并补齐开头静默、句间停顿与结尾微笑，直接叠回 Flow 原生 `1080p` 画面。100% 保留原生清晰牙齿与唇纹，适合同台词竖屏口播。
- **方式二 · `LatentSync-1.6` 逐帧对口型（按需开启，约 `2–3` CU）**
  先把克隆音轨对齐到完整目标时长（禁用 `-shortest`），再用 `LatentSync-1.6`（`512×512`）逐帧重画嘴部并无损回封原始音轨。适合改台词、复用旧视频底子或近景嘴部特写。

## 目录结构

```text
.
├── SKILL.md                               # Agent Skill 主指令（完整 6 步流程与避坑表）
├── references/
│   └── prompts.md                         # 定妆照 JSON 提示词 + Flow 表演提示词模板
├── scripts/
│   ├── align_audio_and_subtitles.py       # 方式一：RMS 包络对比、分句对齐、SVG 字幕压制
│   └── colab_indextts2_latentsync.py      # Colab 参考脚本：IndexTTS-2 + LatentSync-1.6 + QA
├── docs/
│   └── Google会员数字人制作指南.md          # 供人阅读的完整实测指南（工具、流程、原理、踩坑）
└── assets/
    └── digital_human_cheatsheet.png       # 核心方法、方式与工具一图速查
```

## 安装为 Antigravity / Agent Skill

```bash
git clone https://github.com/StoneLovePig/google-digital-human.git ~/.gemini/config/skills/google-digital-human
```

本地依赖：`ffmpeg`、`ffprobe`、`rsvg-convert`、`uv`（可选：`colab` CLI）。

使用方式：准备好 1 张正脸自拍和 25–30 字中文台词，对 Agent 说：

> 按 `google-digital-human` skill 做一条中文数字人，默认先走方式一（分句对齐停顿），需要改台词或抠嘴部特写再开 `LatentSync`。

## 文档与模板

- **完整流程 Skill**：[SKILL.md](./SKILL.md)
- **供人阅读的实测指南**：[docs/Google会员数字人制作指南.md](./docs/Google会员数字人制作指南.md)
- **提示词模板库**：[references/prompts.md](./references/prompts.md)

## License

[MIT](./LICENSE)
