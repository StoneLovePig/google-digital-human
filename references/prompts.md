# Google 数字人提示词模板库

## 1. 定妆照 JSON 模板（Flow · `Nano Banana 3` · `9:16` · `2K` · `思考: 高` · `0` 点数）

### A 款｜年轻清爽科技博主风（浅沙灰立领哑光短夹克 + 纯白内搭）

上传自拍照作为参考素材后使用：

```text
Generate one image of the SAME real Chinese man in his mid-to-late 30s as in the reference photo, strictly following this JSON spec. Keep his identity unmistakable (same face shape, eyes, eyebrows, nose, ears, short neat black hair, hairline, rectangular black-frame half-rim glasses, very light neatly trimmed mustache and chin stubble).
{"critical_constraints": [
 "IDENTITY: exactly the man in the reference photo, not a lookalike",
 "GROOMING_AND_FACE: fresh, clean, well-rested, slightly more polished modern grooming — neat slightly styled hair with subtle natural volume, cleanly evened skin tone, subtle removal of lip blemishes and redness, real skin texture with visible pores, mild natural under-eye shadow only, no heavy wrinkle emphasis and no aging effect",
 "CLOTHING: modern stylish minimalist streetwear / Korean-Japanese fashion creator look — a sleek matte warm stone-grey (or light taupe/sand) tailored stand-collar cropped zip blouson jacket (clean minimalist architectural silhouette, smooth technical matte fabric, subtle silver zip worn slightly open at the top) layered over a crisp pure white heavyweight crewneck T-shirt; fresh, youthful, trendy, effortless, NO logos, NO text, NO prints, NO dad workwear overshirt",
 "TEXT: no text, captions, logos or app interface anywhere",
 "PHONE: no phone, microphone, tripod or second device visible",
 "EXPRESSION: mouth closed, relaxed friendly confident slight smile, calm bright eyes looking straight into the camera, intensity 4 of 10",
 "MEDIUM: must read as an unretouched natural high-quality phone front-camera video frame grab",
 "HANDS: both hands below frame, nothing covering the face or chin"],
"negative_prompt": ["8K, oversharpened, HDR, airbrushed, plastic skin, waxy, doll face, heavy beauty filter", "navy workwear overshirt, flannel, bulky winter parka, old-fashioned sweater, formal suit and tie, plain black t-shirt", "motion blur, mouth open, teeth showing, hand in front of face, microphone", "text, captions, watermark, green fluorescent office light"],
"scene": "modern minimalist bright-warm apartment studio in the evening, sleek neutral light sofa or clean wall with subtle indoor plant and warm soft ambient lamp out of focus, flattering soft key light from front-left",
"camera": "vertical 9:16 phone front camera at eye level, about 60 cm away, clean mid-chest-up medium close-up framing"}
```

### B 款｜都市极简设计师风（灰橄榄粗罗纹半拉链针织 + 白 T 领口）

将上面 `CLOTHING` 替换为：

```text
"CLOTHING: trendy contemporary minimalist creator outfit — a structured, relaxed-fit heavyweight matte dark sage-olive (or washed cool charcoal) quarter-zip knit pullover sweater with clean modern wide ribbed texture and zip pulled slightly down, revealing a crisp pure white crewneck tee peeking neatly underneath; stylish, youthful, urban modern vibe (COS / Uniqlo U / Korean minimalist look), NO logos, NO text, NO prints"
```

### 定制要点

- **必须闭嘴、双手画外**：首帧张嘴会让第一句口型对不上，手遮脸会影响对口型检测。
- **反“塑料美颜”与反“显老”**：同时保留 `real skin texture with visible pores` 与 `no heavy wrinkle emphasis and no aging effect`。
- **穿搭去老气**：避开深蓝工装衬衫、纯黑廉价 T 恤、羽绒服；优先“哑光短夹克/半拉链针织 + 纯白重磅内搭”的叠穿。
- **眼镜/胡须/年龄/性别**：按实际自拍特征逐项改写，不要硬套默认描述。

---

## 2. Flow 出片表演提示词模板（`Omni 1.2 Flash` · `帧` · `9:16` · `720p` · `8 秒` · `24` 点数）

**铁律**：场景、光线、表演全用**英文**；要说的中文台词**不加引号**；结尾写死**无文字/无字幕/无配乐**（否则中文场景词容易被烧成字幕）。

```text
Vertical 9:16 phone selfie talking-head video, one continuous shot. The man from the first frame sits on his sofa in the modern warm minimalist apartment and talks directly to his phone's front camera like a natural, confident Chinese tech creator vlog, relaxed and genuine, medium pace, with a small natural smile and one easy hand gesture rising gently into the lower frame. Natural casual Mandarin Chinese male voice, warm, conversational, with tiny natural pauses between phrases. The person says exactly, in Mandarin Chinese: <替换成25-30字以内的中文台词> The speaker says the line exactly once, word for word, nothing added, then smiles warmly and holds still. Static phone framing with tiny natural micro-movements, real skin texture, no beauty filter, natural room sound only. Absolutely no text, no captions, no subtitles, no watermark, no background music.
```

### 台词长度参考

- `8 秒` 镜头推荐 **25–30 个汉字**（正常口播语速约 3.5–4 字/秒，留出开头 `0.5s` 和结尾 `0.5–1.0s` 微笑收尾）。
- 长文案一律拆成多段 `8 秒` 镜头分开生成再拼接。
