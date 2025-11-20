import os
import requests
import base64
from typing import Optional, Callable
from PIL import Image, ImageEnhance
import fal_client
from config import RENDER_DIR


def log(message: str, callback: Optional[Callable[[str], None]] = None):
    """Helper to log to both print and callback."""
    print(message)
    if callback:
        callback(message)


def upload_image(image_path: str, status_callback: Optional[Callable[[str], None]] = None) -> Optional[str]:
    """
    Uploads an image to fal.ai storage or falls back to base64 encoding.

    Args:
        image_path: Path to the image file.
        status_callback: Optional function to report status updates.

    Returns:
        The URL of the uploaded image or a base64 data URI, or None if failed.
    """
    if not os.path.exists(image_path):
        log(f"✗ Image path not found: {image_path}", status_callback)
        return None

    try:
        log("→ Uploading image to fal.ai storage...", status_callback)
        return fal_client.upload_file(image_path)
    except Exception as e:
        log(f"⚠️ fal upload failed: {e}, trying base64 fallback...", status_callback)
        try:
            with open(image_path, "rb") as f:
                encoded = base64.b64encode(f.read()).decode()
            return f"data:image/png;base64,{encoded}"
        except Exception as e2:
            log(f"✗ Base64 fallback failed: {e2}", status_callback)
            return None


def preprocess_floorplan(image_path: str, status_callback: Optional[Callable[[str], None]] = None) -> str:
    """
    Enhances a floor plan image for better AI interpretation.
    Increases contrast and sharpness.

    Args:
        image_path: Path to the original image.
        status_callback: Optional function to report status updates.

    Returns:
        Path to the enhanced image.
    """
    try:
        img = Image.open(image_path)
        if img.mode != 'RGB':
            img = img.convert('RGB')

        img = ImageEnhance.Contrast(img).enhance(1.3)
        img = ImageEnhance.Sharpness(img).enhance(1.2)

        os.makedirs(RENDER_DIR, exist_ok=True)
        enhanced_filename = os.path.basename(image_path).replace(".png", "_enhanced.png")
        enhanced_path = os.path.join(RENDER_DIR, enhanced_filename)

        img.save(enhanced_path)
        log(f"✓ Enhanced floor plan saved to {enhanced_path}", status_callback)
        return enhanced_path
    except Exception as e:
        log(f"⚠️ Image preprocessing failed: {e}, using original", status_callback)
        return image_path


def save_image(result: dict, filename: str, status_callback: Optional[Callable[[str], None]] = None) -> Optional[str]:
    """
    Saves a generated image from the API result to a file.

    Args:
        result: The dictionary returned by the API.
        filename: The name of the file to save.
        status_callback: Optional function to report status updates.

    Returns:
        The full path to the saved file, or None if failed.
    """
    try:
        images = result.get("images", [])
        if not images:
            log("✗ No images found in result", status_callback)
            return None

        url = images[0].get("url")
        if not url:
            log("✗ No valid URL in result", status_callback)
            return None

        os.makedirs(RENDER_DIR, exist_ok=True)
        full_path = os.path.join(RENDER_DIR, filename)

        response = requests.get(url)
        if response.status_code == 200:
            with open(full_path, "wb") as f:
                f.write(response.content)
            log(f"✓ Saved image to {full_path}", status_callback)
            return full_path
        else:
            log(f"✗ Failed to download image: {response.status_code}", status_callback)
            return None
    except Exception as e:
        log(f"✗ Error saving image: {e}", status_callback)
        return None
