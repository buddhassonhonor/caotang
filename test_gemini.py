from google import genai
from google.genai import types
from PIL import Image
import io

try:
    print("Initializing client...")
    client = genai.Client(api_key="AIzaSyDqYEg8GjqyGL7Jk-2LzZwK4jbpe6V2JLo")
    
    print("Requesting 9:16 image from gemini-3.1-flash-image-preview...")
    response = client.models.generate_content(
        model="gemini-3.1-flash-image-preview",
        contents=["Vertical 9:16 full-frame cinematic Chinese folktale animation still, a beautiful ancient temple under dramatic lightning."],
        config=types.GenerateContentConfig(
            image_config=types.ImageConfig(
                aspect_ratio="9:16"
            )
        )
    )

    for i, candidate in enumerate(response.candidates):
        for part in candidate.content.parts:
            if part.inline_data:
                img_data = part.inline_data.data
                output_file = "test_gemini_9_16.png"
                with open(output_file, "wb") as f:
                    f.write(img_data)
                
                # Check dimensions
                img = Image.open(io.BytesIO(img_data))
                print(f"✅ Success! Image saved as {output_file}")
                print(f"✅ Real Image Resolution: {img.size}")
                break
except Exception as e:
    print(f"Error occurred: {e}")
