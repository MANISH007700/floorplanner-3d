import fal_client
from typing import Optional, List, Tuple, Dict, Any, Callable
from utils import upload_image, preprocess_floorplan, save_image, log
from config import (
    ENHANCED_PROMPT,
    STRENGTH,
    GUIDANCE_SCALE,
    NUM_INFERENCE_STEPS,
    IMAGE_SIZE,
    SEED
)


class House3DGenerator:
    """
    Handles the generation of 3D architectural renders from 2D floor plans
    using the fal.ai API.
    """
    def __init__(self, model: str = "fal-ai/flux/dev"):
        self.model = model

    def generate_from_floorplan(
        self, 
        image_path: str, 
        custom_prompt: Optional[str] = None,
        status_callback: Optional[Callable[[str], None]] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Generates a single 3D render from a floor plan image.

        Args:
            image_path: Path to the floor plan image.
            custom_prompt: Optional custom prompt to override the default.
            status_callback: Optional function to report status updates.

        Returns:
            The result dictionary from fal.ai or None if failed.
        """
        enhanced_image_path = preprocess_floorplan(image_path, status_callback)
        image_url = upload_image(enhanced_image_path, status_callback)
        if not image_url:
            return None

        prompt = custom_prompt or ENHANCED_PROMPT
        log("→ Generating 3D architectural render...", status_callback)
        try:
            return fal_client.run(
                self.model,
                arguments={
                    "prompt": prompt,
                    "image_url": image_url,
                    "strength": STRENGTH,
                    "num_inference_steps": NUM_INFERENCE_STEPS,
                    "guidance_scale": GUIDANCE_SCALE,
                    "image_size": IMAGE_SIZE,
                    "seed": SEED,
                },
            )
        except Exception as e:
            log(f"✗ Render generation failed: {e}", status_callback)
            return None

    def generate_with_multiple_attempts(
        self, 
        image_path: str, 
        custom_prompt: Optional[str] = None, 
        attempts: int = 3,
        status_callback: Optional[Callable[[str], None]] = None
    ) -> List[Tuple[Dict[str, Any], str]]:
        """
        Generates multiple renders with varying parameters to increase success rate.

        Args:
            image_path: Path to the floor plan image.
            custom_prompt: Optional custom prompt.
            attempts: Number of variations to generate.
            status_callback: Optional function to report status updates.

        Returns:
            A list of tuples containing (result, attempt_name).
        """
        results = []
        # Varying strength and guidance scale for different interpretations
        strength_values = [0.5, 0.55, 0.6]
        guidance_values = [10.0, 12.0, 14.0]

        # Ensure we have enough values for the requested attempts
        while len(strength_values) < attempts:
            strength_values.append(0.55)
        while len(guidance_values) < attempts:
            guidance_values.append(12.0)

        for i in range(attempts):
            log(f"→ Attempt {i+1}/{attempts}...", status_callback)
            enhanced_image_path = preprocess_floorplan(image_path, status_callback)
            image_url = upload_image(enhanced_image_path, status_callback)
            if not image_url:
                continue

            prompt = custom_prompt or ENHANCED_PROMPT
            try:
                result = fal_client.run(
                    self.model,
                    arguments={
                        "prompt": prompt,
                        "image_url": image_url,
                        "strength": strength_values[i],
                        "num_inference_steps": NUM_INFERENCE_STEPS,
                        "guidance_scale": guidance_values[i],
                        "image_size": IMAGE_SIZE,
                        "seed": SEED + i,
                    },
                )
                results.append((result, f"attempt_{i+1}"))
                log(f"✓ Attempt {i+1} completed", status_callback)
            except Exception as e:
                log(f"✗ Attempt {i+1} failed: {e}", status_callback)
        return results

    def generate_text_to_image(
        self, 
        custom_prompt: Optional[str] = None,
        status_callback: Optional[Callable[[str], None]] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Generates an architectural image using text-to-image (fallback mode).

        Args:
            custom_prompt: Optional custom prompt.
            status_callback: Optional function to report status updates.

        Returns:
            The result dictionary from fal.ai or None if failed.
        """
        prompt = custom_prompt or ENHANCED_PROMPT
        log("→ Generating architectural image (text-to-image)...", status_callback)
        try:
            return fal_client.run(
                self.model,
                arguments={
                    "prompt": prompt,
                    "num_inference_steps": NUM_INFERENCE_STEPS,
                    "guidance_scale": GUIDANCE_SCALE,
                    "image_size": IMAGE_SIZE,
                },
            )
        except Exception as e:
            log(f"✗ Text-to-image generation failed: {e}", status_callback)
            return None

    def save_all_results(
        self, 
        results: List[Tuple[Dict[str, Any], str]], 
        base_filename: str = "3d_render",
        status_callback: Optional[Callable[[str], None]] = None
    ) -> List[str]:
        """
        Saves all generated results to disk.

        Args:
            results: List of (result, attempt_name) tuples.
            base_filename: Base name for the saved files.
            status_callback: Optional function to report status updates.

        Returns:
            List of paths to saved files.
        """
        saved_files = []
        for i, (result, attempt_name) in enumerate(results):
            filename = f"{base_filename}_{attempt_name}.png"
            saved_file = save_image(result, filename, status_callback)
            if saved_file:
                saved_files.append(saved_file)
        return saved_files
