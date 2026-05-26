# AI 视频全自动生产工作流

> **说明**：此文件总结了利用本地 FLUX RTX 5090 生成原生 9:16 竖版图片，并通过 FFmpeg 极速合成电影感视频的完整规范。

---

## 1. 下次你想做新故事时，你需要发给我什么？

当你准备好一个新故事时，**只需发给我以下内容**即可：

1. **故事文本/原文**：你要讲的完整故事。
2. **主角设定（可选）**：人物特征（比如"白发老翁"、"富态商人"）。如果没有，我会自行发挥。
3. **整体美术风格（可选）**：默认使用"中式水墨动画、矿物颜料、电影质感"。如果想要换风格请说明。
4. **分镜数量不固定**：根据故事的起承转合灵活决定，可多可少，不强制 8 张。

*(把这些发给我后，直接附上一句："**请根据 memory.md 的规范，为我生成新故事的图片和视频**"。)*

---

## 2. 图片生成方案：Antigravity 原生画图工具

目前我们采用最轻量、极速的方案：**完全依赖我（Antigravity）内置的原生画图工具**。

| 指标 | Antigravity 内置画图 |
|------|---------------------|
| 单张耗时 | **~15秒** |
| 输出比例 | 1:1 正方形 (视频合成时会自动等比缩放并上下留黑填充，防止变形) |
| 资源占用 | **0 资源占用** (全云端运行，不吃本地显存) |

由于不需要你在本地跑模型，所以再也不用操心显存、依赖和慢吞吞的进度条了。

---

## 3. 核心铁律（供 AI 在生成提示词时严格遵守）

### ⛔ 铁律 1：绝对避开"汉字/乱码陷阱"
- **千万不能写**：`no text`, `no Chinese characters`, `no calligraphy` 等任何与文字相关的否定词。
- **原因**：写了这些词反而会激活模型的 Attention 机制，凭空捏造乱码。
- **正确做法**：在提示词中**彻底闭口不提**任何关于文字、纸张、字画、牌匾的词汇。

### 🎬 铁律 2：极致的电影感与机位多变（拒绝呆板站桩）
- **必须使用专业电影镜头术语**：
  - `Extreme wide establishing shot, low angle`（极远景仰拍）
  - `Extreme close-up, over-the-shoulder shot`（极度特写过肩镜头）
  - `Tracking shot perspective, backlit`（跟随平视镜头，逆光）
  - `Deep depth of field`（大景深，表现离别）
- **动态光影**：根据情绪搭配光线，如 `stark blue moonlight`、`warm golden lamplight`、`dramatic underlighting`、`dawn fog`。

### 📏 铁律 3：角色一致性（暴力复读策略）
- 采用**"暴力复读"**策略，在每一幕的 Prompt 里都完整重复角色的年龄、脸型、肤色、发型、衣服材质颜色。

### 🎭 铁律 4：双阶段角色参考一致性控制 (Character Reference Workflow)
- **强力约束长相**：对于有 recurring 核心角色（如“李卫”、“老道士”等）的故事，画图前必须先单独生成其概念设定图。
- **引用参考图**：在后续生成场景分镜图时，必须在生图工具的 `ImagePaths` 参数中填入这两个角色设定图的绝对路径，通过图像级对照特征确保多场景下长相和服饰绝对一致。

### 📜 铁律 5：古籍文言原文原则 (Classical Original Text)
- **坚守文化本源**：对于古典文学故事（如《阅微草堂笔记》），一律使用其原汁原味的古汉语原文作为字幕和配音（TTS）的底层文本。严禁翻译为现代白话文，以保留最强烈的文学叙事张力与历史厚重感。

### 🎙️ 铁律 6：配音角色定制与默认值 (TTS Voice Customization)
- **配音选择规范**：
  * **默认配音**：`zh-CN-YunzeNeural`（声音深沉、语速缓慢、饱含世事沧桑与出尘智慧，极其契合警世与古典文言故事，作为项目全局默认配音）。
  * **配置方式**：在 `story.json` 中配置顶级 `"voice"` 字段（例如指定其他音色），`tts_generator.py` 会自动解析并生成对应音色的 wav 文件。若未配置，系统会自动回退使用默认的 `zh-CN-YunzeNeural`。

---

## 4. 官方视觉风格库与 Prompt 模板 (Visual Style Library & Prompt Templates)

为了支持不同故事题材的艺术表达，我们建立了一套多风格选择体系：

### 🎨 风格 A：中式水墨动画风 (Traditional Chinese Folktale Animation)
- **适用场景**：阅微草堂笔记、聊斋志异等古典神仙鬼怪故事。
- **视觉特征**：手绘墨线、矿物颜料着色、水墨晕染、连环画动画质感。
- **标准前缀**：
  ```text
  Vertical 9:16 full-frame cinematic Chinese folktale animation still, hand-painted ink linework with mineral pigments.
  ```

### 🌸 风格 B：禅意写意水墨风 (Zen Minimalist Ink)
- **适用场景**：佛理禅语、意境散文、诗词意境。
- **视觉特征**：大面积留白、空灵淡雅、单色墨晕加局部金色/冷色微光、出尘感。
- **标准前缀**：
  ```text
  Vertical 9:16 full-frame cinematic Zen ink painting still, ethereal, minimalist, soft brushstrokes, monochrome with subtle golden washes.
  ```

### 📷 风格 C：逼真写实禅意风 (Photorealistic Zen - 超清大片质感)
- **适用场景**：深度哲学哲理、高清写实视觉、强烈虚实对比、需要极致细节和真实光影的故事。
- **视觉特征**：真实世界质感（木纹、岩石纹理、水面反射）、大光圈浅景深、丁达尔光效（体积光）、纤毫毕现的微观细节、超高分辨率写实。
- **标准前缀**：
  ```text
  Vertical 9:16 full-frame ultra-realistic cinematic photo, high fidelity, 8k resolution, photorealistic, intricate textures, shallow depth of field, serene and transcendent Zen atmosphere.
  ```

### 🎬 Prompt 组装公式
```text
[选定的风格前缀] + [主体角色的极致细节描述] + [本幕的专业电影机位与景深] + [本幕的具体光影/丁达尔光] + [人物动作与意境构图细节]
```

---

## 5. 视频合成方案：FFmpeg + NVENC

使用 `ffmpeg_video_maker.py` 脚本，它：
- 只用 Python 生成静态字幕 PNG（瞬间完成）
- 把推拉镜头（zoompan）、等比缩放（scale）、字幕叠加、音频对齐全部交给原生 FFmpeg C 语言底层
- 使用超级放大法（Upscale Trick）完美根治了 zoompan 像素抖动的 Bug
- 最终用 5090 的 NVENC 硬件编码器秒级压缩输出

### 运行命令
```bash
python ffmpeg_video_maker.py story目录名
```

输出文件：`story目录名/video/story目录名_output.mp4`

---

## 6. 完整的一键流程（从故事到成片）

你只需要告诉我你要做什么故事，剩下的**全部交给我**：

1. **我来生成配置**：自动帮你写好 `story.json` 和所有的场景提示词。
2. **我来画图**：自动调用我的内置工具，并发生成所有场景图片并保存。
3. **你来执行命令**（或者我替你执行）：
   ```bash
   # 1. 生成 TTS 语音
   python tts_generator.py story目录名

   # 2. FFmpeg 极速合成视频（带推拉镜头 + NVENC 硬件加速）
   python ffmpeg_video_maker.py story目录名
   ```

总耗时预估：**全部走完只要一两分钟，电脑零负担！**

---

## 7. 交付物规范与自媒体发布整理 (Delivery & Submitting Specification)

当视频和配音生成完毕后，**必须在 story 目录下自动完成交付物整理**，以便于直接用于自媒体（抖音、小红书、B站等）一键发布。

### 目录结构规范：
在 `story目录名/` 下新建 `video` 文件夹，包含以下三个文件：
1. **`story目录名_output.mp4`**：最终合成好的 9:16 高画质 MP4 视频文件。
2. **`cover.png`**：视频封面图。直接从 `images/01_cover.png` 复制并重命名而来。
3. **`info.txt`**：一键发布的推广标题、描述和热门话题标签。
   - **标题 (Title)**：极具自媒体感染力的抓人标题。
   - **描述 (Description)**：对故事内容的精彩解读与引发思考的互动提问。
   - **标签 (Tags)**：**严控在 4 个以内**（不要超过4个），只保留最核心、曝光率最高的话题。
