import os
import sys
import json
import requests

def ensure_dir(path):
    folder = os.path.dirname(path)
    if folder and not os.path.exists(folder):
        os.makedirs(folder, exist_ok=True)

def generate_tts(text, output_path, subscription_key, region, voice_name="zh-CN-YunzeNeural"):
    url = f"https://{region}.tts.speech.microsoft.com/cognitiveservices/v1"
    headers = {
        "Ocp-Apim-Subscription-Key": subscription_key,
        "Content-Type": "application/ssml+xml",
        "X-Microsoft-OutputFormat": "riff-24khz-16bit-mono-pcm",
        "User-Agent": "StoryTTS"
    }
    
    # 过滤掉不支持的字符
    safe_text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    
    ssml = f"""<speak version='1.0' xml:lang='zh-CN'>
    <voice xml:lang='zh-CN' name='{voice_name}'>
        <prosody rate="-10%" pitch="-5%">
            {safe_text}
        </prosody>
    </voice>
</speak>"""

    response = requests.post(url, headers=headers, data=ssml.encode('utf-8'))
    if response.status_code == 200:
        with open(output_path, "wb") as f:
            f.write(response.content)
        print(f"Generated TTS: {output_path}")
        return True
    else:
        print(f"TTS Failed: {response.status_code} - {response.text}")
        return False

def main():
    if len(sys.argv) < 2:
        print("Usage: python tts_generator.py <story_dir>")
        sys.exit(1)
        
    base_dir = sys.argv[1]
    json_path = os.path.join(base_dir, "story.json")
    
    with open(json_path, "r", encoding="utf-8") as f:
        cfg = json.load(f)
        
    # Azure TTS credentials from user
    subscription_key = "7e6ab90328cc44c7bb43147c581118f2"
    region = "eastasia"
    
    audio_dir = os.path.join(base_dir, "audio")
    ensure_dir(audio_dir + "/")
    
    voice_name = cfg.get("voice", "zh-CN-YunzeNeural")
    
    for page in cfg["pages"]:
        # Determine text
        if page["type"] == "cover":
            text = page.get("title", "") + "。" + page.get("subtitle", "")
            cover_text = page.get("text", "").strip()
            if cover_text:
                text += "。" + cover_text
        else:
            text = page.get("text", "")
            
        if not text.strip():
            continue
            
        audio_filename = f"{page['id']}.wav"
        audio_path = os.path.join(audio_dir, audio_filename)
        
        if page["type"] != "cover" and os.path.exists(audio_path):
            # Already exists and is correct, skip to save API calls
            continue
            
        success = generate_tts(text, audio_path, subscription_key, region, voice_name)
        if success:
            page["audio"] = f"audio/{audio_filename}"
            
    # Save back
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)
        
    print("TTS generation completed and story.json updated.")

if __name__ == "__main__":
    main()
