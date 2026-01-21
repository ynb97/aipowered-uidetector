"""Flask API routes for UI detection."""

import logging
import base64
from flask import Flask, request, jsonify
from app.services.vision_service import ClaudeVisionService
from app.services.image_service import ImageProcessor
from app.core.exceptions import VisionServiceError, ImageProcessingError
from app.core.utils import (
    save_detection_result,
    save_annotated_image,
    is_valid_url,
    download_image_from_url
)

logger = logging.getLogger(__name__)

# Initialize services once
vision_service = ClaudeVisionService()


def register_routes(app: Flask):
    """Register all API routes on the Flask app."""
    
    @app.route('/detect-ui-elements', methods=['POST'])
    def detect_ui_elements():
        """
        Detect UI elements in the provided screenshot.
        
        Expected JSON (Option 1 - Base64):
            {
                "image": "<base64_encoded_string>"
            }
        
        Expected JSON (Option 2 - URL):
            {
                "image_url": "https://example.com/screenshot.png"
            }
        
        Returns:
            JSON with detected elements, bounding boxes, and file paths.
        """
        try:
            if not request.is_json:
                return jsonify({"error": "Content-Type must be application/json"}), 400
            
            data = request.get_json()
            
            # Determine input type: base64 or URL
            base64_image = None
            image_source = None
            
            if 'image' in data:
                # Base64 input
                if not isinstance(data['image'], str) or len(data['image']) < 100:
                    return jsonify({"error": "Invalid image data. Must be base64 encoded string."}), 400
                
                base64_image = data['image']
                image_source = "base64"
                logger.info("Received UI detection request with base64 image")
                
            elif 'image_url' in data:
                # URL input
                url = data['image_url']
                
                if not isinstance(url, str) or not is_valid_url(url):
                    return jsonify({"error": "Invalid image_url. Must be a valid HTTP/HTTPS URL."}), 400
                
                # Download image from URL
                image_bytes = download_image_from_url(url)
                base64_image = base64.b64encode(image_bytes).decode()
                image_source = url
                logger.info(f"Received UI detection request with URL: {url}")
                
            else:
                return jsonify({
                    "error": "Missing input. Provide either 'image' (base64) or 'image_url'."
                }), 400
            
            # Process image
            original_image = ImageProcessor.decode_base64(base64_image)
            resized_image = ImageProcessor.resize_for_analysis(original_image, max_size=1568)
            
            # Detect image format for correct media type
            media_type = ImageProcessor.get_image_format(resized_image)
            resized_base64 = ImageProcessor.encode_to_base64(resized_image)
            
            # Call vision service with correct media type
            result = vision_service.detect(resized_base64, media_type=media_type)
            
            # Add metadata
            result['analyzed_dimensions'] = {
                'width': resized_image.width,
                'height': resized_image.height,
                'original_width': original_image.width,
                'original_height': original_image.height
            }
            result['analyzed_image'] = resized_base64
            result['source'] = image_source
            result['media_type'] = media_type
            
            # Save outputs using helper functions
            annotated_path = save_annotated_image(resized_image, result.get('elements', []))
            json_path = save_detection_result(result)
            
            result['annotated_image_path'] = annotated_path
            result['saved_to'] = json_path
            
            logger.info(
                f"Successfully processed request with {len(result.get('elements', []))} elements. "
                f"Saved to: {json_path}, {annotated_path}"
            )
            return jsonify(result), 200
            
        except VisionServiceError as e:
            logger.error(f"Vision service error: {str(e)}")
            return jsonify({"error": "AI vision service unavailable", "details": str(e)}), 503
        except ImageProcessingError as e:
            logger.error(f"Image processing error: {str(e)}")
            return jsonify({"error": "Image processing failed", "details": str(e)}), 400
        except Exception as e:
            logger.error(f"Unexpected error: {str(e)}", exc_info=True)
            return jsonify({"error": "Internal server error", "details": str(e)}), 500
    