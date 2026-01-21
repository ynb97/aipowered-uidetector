"""Image processing utilities."""

import base64
import logging
import io
from typing import Tuple
from PIL import Image
from app.core.exceptions import ImageProcessingError, InvalidImageFormatError
logger = logging.getLogger(__name__)

class ImageProcessor:
    """Handles image decoding, validation, and preprocessing."""
    
    SUPPORTED_FORMATS = {"PNG", "JPEG", "JPG"}
    MAX_SIZE_MB = 10
    
    @staticmethod
    def decode_base64(base64_string: str) -> Image.Image:
        """
        Decode base64 string to PIL Image.
        
        Args:
            base64_string: Base64 encoded image string.
            
        Returns:
            PIL.Image.Image: Decoded image object.
            
        Raises:
            ImageProcessingError: If decoding fails.
        """
        try:
            image_data = base64.b64decode(base64_string)
            image = Image.open(io.BytesIO(image_data))
            return image
        except Exception as e:
            raise ImageProcessingError(f"Failed to decode image: {str(e)}")
    
    @staticmethod
    def get_image_format(image: Image.Image) -> str:
        """
        Get the image format/media type.
        
        Args:
            image: PIL Image object.
            
        Returns:
            Media type string (e.g., 'image/png', 'image/jpeg').
        """
        format_map = {
            'PNG': 'image/png',
            'JPEG': 'image/jpeg',
            'JPG': 'image/jpeg',
            'WEBP': 'image/webp',
            'GIF': 'image/gif'
        }
        
        image_format = image.format or 'PNG'
        media_type = format_map.get(image_format.upper(), 'image/png')
        
        logger.info(f"Detected image format: {image_format} -> {media_type}")
        return media_type

    @staticmethod
    def draw_bounding_boxes(image: Image.Image, elements: list) -> Image.Image:
        """
        Draw bounding boxes on image with labels.
        
        Args:
            image: PIL Image object.
            elements: List of detected elements with bounds.
            
        Returns:
            Image with bounding boxes drawn.
        """
        from PIL import ImageDraw
        
        img_copy = image.copy()
        draw = ImageDraw.Draw(img_copy)
        width, height = img_copy.size
        
        colors = [
            "#FF0000", "#0000FF", "#00FF00", "#FF8C00", "#800080", 
            "#00FFFF", "#FF00FF", "#FFD700"
        ]
        
        for idx, element in enumerate(elements):
            bounds = element.get("bounds", [0, 0, 0, 0])
            color = colors[idx % len(colors)]
            
            xmin, ymin, xmax, ymax = [int(x) for x in bounds]
            
            # Clamp to image bounds
            xmin = max(0, min(xmin, width))
            ymin = max(0, min(ymin, height))
            xmax = max(0, min(xmax, width))
            ymax = max(0, min(ymax, height))
            
            # Draw rectangle
            draw.rectangle([xmin, ymin, xmax, ymax], outline=color, width=4)
            
            # Draw label with background
            label = f"{idx+1}. {element.get('type', 'unknown')} ({element.get('confidence', 0):.0%})"
            label_y = ymin - 20 if ymin > 20 else ymin + 2
            
            bbox = draw.textbbox((xmin, label_y), label)
            draw.rectangle(bbox, fill=color)
            draw.text((xmin + 2, label_y + 2), label, fill="white")
        
        logger.info(f"Drew {len(elements)} bounding boxes on image")
        return img_copy

    
    @staticmethod
    def resize_for_analysis(image: Image.Image, max_size: int = 1568) -> Image.Image:
        """
        Resize images to a standard size
        
        Args:
            image: Original PIL Image.
            max_size: Maximum dimension - 1568px.
            
        Returns:
            Resized image maintaining aspect ratio.
        """
        width, height = image.size
        
        # Only resize if larger than max_size
        if max(width, height) <= max_size:
            logger.info(f"Image {width}x{height} is within {max_size}px limit, no resize needed")
            return image
        
        # Calculate new dimensions maintaining aspect ratio
        if width > height:
            new_width = max_size
            new_height = int(height * (max_size / width))
        else:
            new_height = max_size
            new_width = int(width * (max_size / height))
        
        resized = image.resize((new_width, new_height), Image.Resampling.LANCZOS)
        logger.info(f"Resized image from {width}x{height} to {new_width}x{new_height}")
        return resized

    
    @staticmethod
    def encode_to_base64(image: Image.Image) -> str:
        """
        Encode PIL Image to base64 string.
        
        Args:
            image: PIL Image object.
            
        Returns:
            str: Base64 encoded string.
        """
        buffered = io.BytesIO()
        image.save(buffered, format=image.format or "PNG")
        return base64.b64encode(buffered.getvalue()).decode()
