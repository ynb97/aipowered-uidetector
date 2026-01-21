"""Flask API routes for UI detection."""

import logging
import json
import os
from datetime import datetime
from app.services.image_service import ImageProcessor
from app.core.exceptions import ImageProcessingError
import requests as http_requests

logger = logging.getLogger(__name__)


SAMPLES_DIR = "samples"
os.makedirs(SAMPLES_DIR, exist_ok=True)


def save_detection_result(result: dict, prefix: str = "output") -> str:
    """Save detection result to JSON file."""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{prefix}_{timestamp}.json"
    filepath = os.path.join(SAMPLES_DIR, filename)
    
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
    
    logger.info(f"Saved detection result to {filepath}")
    return filepath

def save_annotated_image(image, elements: list, prefix: str = "annotated") -> str:
    """
    Save annotated image with bounding boxes.
    
    Args:
        image: PIL Image object.
        elements: List of detected elements.
        prefix: Filename prefix.
        
    Returns:
        Path to saved image file.
    """
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{prefix}_{timestamp}.png"
    filepath = os.path.join(SAMPLES_DIR, filename)
    
    # Draw bounding boxes
    annotated_image = ImageProcessor.draw_bounding_boxes(image, elements)
    
    # Save image
    annotated_image.save(filepath, format='PNG')
    
    logger.info(f"Saved annotated image to {filepath}")
    return filepath

def is_valid_url(url: str) -> bool:
    """Check if string is a valid URL."""
    return url.startswith(('http://', 'https://'))


def download_image_from_url(url: str, timeout: int = 10) -> bytes:
    """
    Download image from URL.
    
    Args:
        url: Image URL.
        timeout: Request timeout in seconds.
        
    Returns:
        Image bytes.
        
    Raises:
        ImageProcessingError: If download fails.
    """
    try:
        logger.info(f"Downloading image from URL: {url}")
        response = http_requests.get(url, timeout=timeout, stream=True)
        response.raise_for_status()
        
        # Check content type
        content_type = response.headers.get('Content-Type', '')
        if not content_type.startswith('image/'):
            raise ImageProcessingError(
                f"URL does not point to an image. Content-Type: {content_type}"
            )
        
        # Check file size (max 10MB)
        content_length = response.headers.get('Content-Length')
        if content_length and int(content_length) > 10 * 1024 * 1024:
            raise ImageProcessingError("Image too large (max 10MB)")
        
        return response.content
        
    except http_requests.exceptions.Timeout:
        raise ImageProcessingError(f"Timeout downloading image from {url}")
    except http_requests.exceptions.RequestException as e:
        raise ImageProcessingError(f"Failed to download image: {str(e)}")

