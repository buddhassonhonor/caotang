# -*- coding: utf-8 -*-
"""
基于原生 FFmpeg 的极速视频合成方案
彻底抛弃 moviepy 的龟速 CPU 逐帧渲染，将缩放特效（zoompan）交给底层 FFmpeg 处理
"""

import os
import sys
import json
import math
import subprocess
from PIL import Image, ImageDraw, ImageFont

def ensure_dir(path: str):
    folder = os.path.dirname(path)
    if folder and not os.path.exists(folder):
        os.makedirs(folder, exist_ok=True)

def load_json(path: str):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def load_font(primary_path: str, fallback_path: str, size: int):
    if primary_path and os.path.exists(primary_path):
        return ImageFont.truetype(primary_path, size=size)
    if fallback_path and os.path.exists(fallback_path):
        return ImageFont.truetype(fallback_path, size=size)
    try:
        return ImageFont.truetype("arial.ttf", size=size)
    except Exception:
        return ImageFont.load_default()

def wrap_text(text, font, max_width):
    temp_img = Image.new("RGB", (10, 10), "white")
    draw = ImageDraw.Draw(temp_img)
    lines = []
    current = ""
    for ch in text:
        if ch == "\n":
            lines.append(current)
            current = ""
            continue
        trial = current + ch
        bbox = draw.textbbox((0, 0), trial, font=font)
        width = bbox[2] - bbox[0]
        if width <= max_width or current == "":
            current = trial
        else:
            lines.append(current)
            current = ch
    if current:
        lines.append(current)
    return "\n".join(lines)

def rounded_rect(draw, box, radius, fill, outline=None, outline_width=1):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=outline_width)

def get_layout_boxes(video_w, video_h):
    return {
        "cover_box":  (90, 130, video_w - 90, 500),
        "story_bottom": (70, video_h - 400, video_w - 70, video_h - 100),
        "quote_box":  (70, video_h - 400, video_w - 70, video_h - 100)
    }

def create_subtitle_image(page, cfg, out_path):
    video_cfg = cfg["video"]
    fonts_cfg = cfg["fonts"]
    W = video_cfg["width"]
    H = video_cfg["height"]
    boxes = get_layout_boxes(W, H)

    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)

    title_font = load_font(fonts_cfg.get("title"), fonts_cfg.get("fallback"), 64)
    subtitle_font = load_font(fonts_cfg.get("text"), fonts_cfg.get("fallback"), 34)
    text_font = load_font(fonts_cfg.get("text"), fonts_cfg.get("fallback"), 42)

    panel_fill = (20, 20, 20, 160)     
    panel_outline = (100, 100, 100, 100)  
    shadow_fill = (0, 0, 0, 80)
    text_color = (245, 245, 245, 255)

    if page["type"] == "cover":
        title_text = page.get("title", "")
        subtitle_text = page.get("subtitle", "")
        if title_text or subtitle_text:
            x1, y1, x2, y2 = boxes["cover_box"]
            rounded_rect(draw, (x1 + 6, y1 + 8, x2 + 6, y2 + 8), 28, shadow_fill)
            rounded_rect(draw, (x1, y1, x2, y2), 28, panel_fill, panel_outline, 2)
            inner_x, inner_y, inner_w = x1 + 38, y1 + 36, (x2 - x1) - 76
            wrapped_title = wrap_text(title_text, title_font, inner_w)
            draw.multiline_text((inner_x, inner_y), wrapped_title, font=title_font, fill=text_color, spacing=12)
            if subtitle_text:
                draw.multiline_text((inner_x, inner_y + 100), wrap_text(subtitle_text, subtitle_font, inner_w), font=subtitle_font, fill=(200, 200, 200, 255), spacing=8)
        
        # If cover page has text, also render the story text at the bottom
        text = page.get("text", "")
        if text:
            x1, y1, x2, y2 = boxes["story_bottom"]
            rounded_rect(draw, (x1 + 6, y1 + 8, x2 + 6, y2 + 8), 26, shadow_fill)
            rounded_rect(draw, (x1, y1, x2, y2), 26, panel_fill, panel_outline, 2)
            inner_x, inner_y, inner_w = x1 + 34, y1 + 30, (x2 - x1) - 68
            wrapped = wrap_text(text, text_font, inner_w)
            draw.multiline_text((inner_x, inner_y), wrapped, font=text_font, fill=text_color, spacing=12)
    else:
        text = page.get("text", "")
        if text:
            x1, y1, x2, y2 = boxes["story_bottom"]
            rounded_rect(draw, (x1 + 6, y1 + 8, x2 + 6, y2 + 8), 26, shadow_fill)
            rounded_rect(draw, (x1, y1, x2, y2), 26, panel_fill, panel_outline, 2)
            inner_x, inner_y, inner_w = x1 + 34, y1 + 30, (x2 - x1) - 68
            wrapped = wrap_text(text, text_font, inner_w)
            draw.multiline_text((inner_x, inner_y), wrapped, font=text_font, fill=text_color, spacing=12)

    canvas.save(out_path)
    return out_path

import wave

def get_audio_duration(audio_path):
    with wave.open(audio_path, 'r') as f:
        frames = f.getnframes()
        rate = f.getframerate()
        return frames / float(rate)

def process_scene(page, cfg, base_dir, scene_index, temp_dir):
    W = cfg["video"]["width"]
    H = cfg["video"]["height"]
    fps = cfg["video"].get("fps", 30)

    # 计算总时长
    pre_hold = float(page.get("pre_hold", 0.4))
    post_hold = float(page.get("post_hold", 0.8))
    audio_file = page.get("audio")
    audio_path = os.path.join(base_dir, audio_file) if audio_file else None
    
    if audio_path and os.path.exists(audio_path):
        text_time = get_audio_duration(audio_path)
    else:
        chars_per_sec = float(page.get("chars_per_sec", 6.0))
        text_time = max(1, len(page.get("text", ""))) / chars_per_sec
        
    total_duration = pre_hold + text_time + post_hold

    # 1. 生成字幕透明图片
    sub_img_path = os.path.join(temp_dir, f"sub_{scene_index:02d}.png")
    create_subtitle_image(page, cfg, sub_img_path)

    image_path = os.path.join(base_dir, page["image"])
    out_mp4 = os.path.join(temp_dir, f"scene_{scene_index:02d}.mp4")
    
    # 2. 构造 FFmpeg 命令
    zoom = abs(float(page.get("zoom", 0.05)))
    total_frames = int(total_duration * fps)
    
    # ===== 抖动根治方案（业界公认） =====
    # zoompan 的抖动是由于内部像素坐标取整（浮点->整数）造成的。
    # 唯一有效的解决方案：在 zoompan 之前，把图片超级放大（如 8x），
    # 让 zoompan 在超高分辨率下计算坐标，取整误差变得肉眼不可见。
    # zoompan 的 s= 参数负责把画面缩回目标分辨率。
    zoom_step = zoom / total_frames if total_frames > 0 else 0
    
    # 先放大 2 倍（平衡速度、画质与精度），再让 zoompan 输出目标尺寸
    upscale_w = W * 2
    upscale_h = H * 2
    zoompan_expr = (
        f"zoompan="
        f"z='1.0+{zoom_step}*on':"
        f"d={total_frames}:"
        f"x='iw/2-(iw/zoom/2)':"
        f"y='ih/2-(ih/zoom/2)':"
        f"s={W}x{H}:"
        f"fps={fps}"
    )

    # 滤镜链：超级放大并带黑边居中 -> 推拉镜头(输出目标分辨率) -> 覆盖字幕
    scale_and_pad = f"scale={upscale_w}:{upscale_h}:force_original_aspect_ratio=decrease,pad={upscale_w}:{upscale_h}:(ow-iw)/2:(oh-ih)/2:black"
    filter_complex = f"[0:v]{scale_and_pad}[big];[big]{zoompan_expr}[bg];[bg][1:v]overlay=0:0[outv]"

    ffmpeg_exe = r"C:\Users\45684\miniconda3\envs\flux\Lib\site-packages\imageio_ffmpeg\binaries\ffmpeg-win-x86_64-v7.1.exe"
    if not os.path.exists(ffmpeg_exe):
        ffmpeg_exe = 'ffmpeg' # Fallback

    cmd = [
        ffmpeg_exe, '-y', '-hide_banner', '-loglevel', 'error',
        '-i', image_path, # [0:v] 单张静态图，不加 -loop 1！
        '-loop', '1', '-framerate', str(fps), '-t', str(total_duration), '-i', sub_img_path # [1:v] 字幕图
    ]
    
    # 添加音频
    if audio_path and os.path.exists(audio_path):
        # 使用 adelay 将音频延后 pre_hold 时间播放，并使用 apad 填充末尾 exactly post_hold 秒的静音以对齐视频长度
        delay_ms = int(pre_hold * 1000)
        filter_complex += f";[2:a]adelay={delay_ms}|{delay_ms},apad=pad_dur={post_hold}[outa]"
        cmd.extend(['-t', str(total_duration), '-i', audio_path])
        cmd.extend(['-filter_complex', filter_complex, '-map', '[outv]', '-map', '[outa]'])
    else:
        # 如果没有音频，生成对应时长的静音
        filter_complex += f";anullsrc=r=44100:cl=stereo:d={total_duration}[outa]"
        cmd.extend(['-filter_complex', filter_complex, '-map', '[outv]', '-map', '[outa]'])

    # 编码参数 (使用 NVENC)
    cmd.extend([
        '-c:v', 'h264_nvenc', '-preset', 'fast', '-pix_fmt', 'yuv420p',
        '-c:a', 'aac', '-b:a', '128k',
        out_mp4
    ])

    print(f"[{scene_index:02d}/{len(cfg['pages'])}] 正在使用 FFmpeg 渲染: {page['id']} ...")
    subprocess.run(cmd, check=True)
    return out_mp4

def main():
    if len(sys.argv) < 2:
        print("用法: python ffmpeg_video_maker.py <目录名>")
        sys.exit(1)
        
    base_dir = sys.argv[1]
    json_path = os.path.join(base_dir, "story.json")
    if not os.path.exists(json_path):
        print(f"找不到配置文件: {json_path}")
        sys.exit(1)
        
    cfg = load_json(json_path)
    video_dir = os.path.join(base_dir, "video")
    if not os.path.exists(video_dir):
        os.makedirs(video_dir, exist_ok=True)
    output_name = f"{os.path.basename(os.path.normpath(base_dir))}_output.mp4"
    output_path = os.path.join(video_dir, output_name)
    temp_dir = os.path.join(base_dir, "temp_ffmpeg")
    ensure_dir(os.path.join(temp_dir, "test"))

    scene_files = []
    
    # 1. 逐个渲染场景
    for idx, page in enumerate(cfg["pages"]):
        mp4_path = process_scene(page, cfg, base_dir, idx + 1, temp_dir)
        scene_files.append(mp4_path)

    # 2. 合并视频
    print("\n所有分镜渲染完毕，正在合并最终视频...")
    concat_txt = os.path.join(temp_dir, "concat.txt")
    with open(concat_txt, "w", encoding="utf-8") as f:
        for mp4 in scene_files:
            filename = os.path.basename(mp4)
            f.write(f"file '{filename}'\n")

    ffmpeg_exe = r"C:\Users\45684\miniconda3\envs\flux\Lib\site-packages\imageio_ffmpeg\binaries\ffmpeg-win-x86_64-v7.1.exe"
    if not os.path.exists(ffmpeg_exe):
        ffmpeg_exe = 'ffmpeg'

    concat_cmd = [
        ffmpeg_exe, '-y', '-hide_banner', '-loglevel', 'error',
        '-f', 'concat', '-safe', '0', '-i', concat_txt,
        '-c', 'copy', output_path
    ]
    subprocess.run(concat_cmd, check=True)
    
    print(f"完成！请查看：{output_path}")

if __name__ == "__main__":
    main()
