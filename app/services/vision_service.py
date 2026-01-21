"""AI vision service for UI component detection."""

import json
import re
import logging
import os
from datetime import datetime
from typing import Dict, Any
import anthropic
from app.core.config import settings
from app.core.exceptions import VisionServiceError, JSONParsingError

logger = logging.getLogger(__name__)

# Ensure logs directory exists
LOGS_DIR = "logs"
os.makedirs(LOGS_DIR, exist_ok=True)


class ClaudeVisionService():
    """
    UI detection service using Claude 3.5 Sonnet.
    
    This implementation uses Anthropic's Claude model to analyze
    UI screenshots and identify components with bounding boxes.
    """
    
    SYSTEM_PROMPT = """You are an expert UI/UX analyst. Analyze the provided screenshot and identify all meaningful UI components.

For each component, provide:
1. type: Component category (button, card, input, navbar, icon, text_section, badge, slider, switch, panel, etc.)
2. confidence: Float between 0.0-1.0 indicating detection certainty
3. description: Detailed description including position, visual characteristics, and purpose
4. bounds: Bounding box as [xmin, xmax, ymin, ymax] in exact pixel coordinates

Return ONLY valid JSON:
{
  "elements": [
    {
      "type": "button",
      "confidence": 0.95,
      "description": "Primary CTA button in top-right corner",
      "bounds": [800, 900, 140, 180]
    }
  ]
}"""
    
    def __init__(self):
        """Initialize Claude client with API key from settings."""
        try:
            self.client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)
            self.model = settings.MODEL_NAME
            logger.info(f"Initialized ClaudeVisionService with model {self.model}")
        except Exception as e:
            raise VisionServiceError(f"Failed to initialize Claude client: {str(e)}")
    
    def _save_llm_output(self, raw_response: str, parsed_result: Dict[str, Any] = None) -> str:
        """
        Save raw LLM output and parsed result to log files.
        
        Args:
            raw_response: Raw text from LLM API.
            parsed_result: Parsed JSON result (optional).
            
        Returns:
            Path to saved log file.
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]  # milliseconds
        
        # Save raw output
        raw_filename = f"llm_raw_{timestamp}.txt"
        raw_filepath = os.path.join(LOGS_DIR, raw_filename)
        
        with open(raw_filepath, 'w', encoding='utf-8') as f:
            f.write("=" * 80 + "\n")
            f.write(f"TIMESTAMP: {datetime.now().isoformat()}\n")
            f.write(f"MODEL: {self.model}\n")
            f.write("=" * 80 + "\n\n")
            f.write("RAW LLM RESPONSE:\n")
            f.write("-" * 80 + "\n")
            f.write(raw_response)
            f.write("\n" + "-" * 80 + "\n")
        
        logger.info(f"Saved raw LLM output to {raw_filepath}")
        
        # Save parsed result if available
        if parsed_result:
            parsed_filename = f"llm_parsed_{timestamp}.json"
            parsed_filepath = os.path.join(LOGS_DIR, parsed_filename)
            
            with open(parsed_filepath, 'w', encoding='utf-8') as f:
                json.dump({
                    "timestamp": datetime.now().isoformat(),
                    "model": self.model,
                    "parsed_result": parsed_result
                }, f, indent=2, ensure_ascii=False)
            
            logger.info(f"Saved parsed result to {parsed_filepath}")
        
        return raw_filepath
    
    def detect(self, base64_image: str, media_type: str = "image/png") -> Dict[str, Any]:
        """
        Detect UI elements using LLM API.
        
        Args:
            base64_image: Base64 encoded image string.
            media_type: Image media type (e.g., 'image/png', 'image/jpeg').
            
        Returns:
            Dict containing list of detected elements.
            
        Raises:
            VisionServiceError: If API call fails.
        """
        try:
            logger.info("Sending image to Claude for analysis")
            
            response = self.client.messages.create(
                model=self.model,
                max_tokens=settings.MAX_TOKENS,
                system=self.SYSTEM_PROMPT,
                messages=[{
                    "role": "user",
                    "content": [
                        {
                            "type": "image",
                            "source": {
                                "type": "base64",
                                "media_type": media_type,
                                "data": base64_image
                            }
                        },
                        {
                            "type": "text",
                            "text": "Analyze this UI screenshot and return the JSON output."
                        }
                    ]
                }]
            )
            
            raw_text = response.content[0].text
            logger.debug(f"Received response from Claude: {raw_text[:200]}...")
            
            # Save raw LLM output immediately
            self._save_llm_output(raw_text)
            
            # Parse and validate
            parsed_result = self._parse_json_response(raw_text)
            validated_result = self._validate_and_normalize(parsed_result)
            
            # Save parsed result too
            self._save_llm_output(raw_text, validated_result)
            
            logger.info(f"Successfully detected {len(validated_result['elements'])} UI elements")
            return validated_result
            
        except anthropic.APIError as e:
            logger.error(f"Claude API error: {str(e)}")
            raise VisionServiceError(f"Claude API request failed: {str(e)}")
        except Exception as e:
            logger.error(f"Unexpected error in vision service: {str(e)}")
            raise VisionServiceError(f"Vision detection failed: {str(e)}")
    
    def _parse_json_response(self, text: str) -> Dict[str, Any]:
        """
        Extract and parse JSON from model response with aggressive error handling.
        
        Args:
            text: Raw text response from model.
            
        Returns:
            Parsed JSON dictionary.
            
        Raises:
            JSONParsingError: If JSON extraction/parsing fails.
        """
        import json5
        
        # Strategy 1: Try direct parsing with json5
        try:
            return json5.loads(text)
        except Exception:
            pass
        
        # Strategy 2: Extract JSON from markdown code blocks
        patterns = [
            r'```json\s*(\{.*?\})\s*```',
            r'```\s*(\{.*?\})\s*```',
            r'(\{[\s\S]*"elements"[\s\S]*\})'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.DOTALL)
            if match:
                json_str = match.group(1)
                try:
                    return json5.loads(json_str)
                except Exception:
                    try:
                        return json.loads(json_str)
                    except Exception:
                        pass
        
        # Strategy 3: Clean common JSON errors
        try:
            cleaned = text
            cleaned = re.sub(r',(\s*[}\]])', r'\1', cleaned)
            cleaned = re.sub(r'\}(\s*)\{', r'},\1{', cleaned)
            json_match = re.search(r'\{.*"elements".*\}', cleaned, re.DOTALL)
            if json_match:
                return json.loads(json_match.group())
        except Exception:
            pass
        
        # Strategy 4: Reconstruct from elements
        try:
            element_pattern = r'\{\s*"type":\s*"[^"]+".+?\}'
            elements = re.findall(element_pattern, text, re.DOTALL)
            if elements:
                elements_str = ',\n'.join(elements)
                reconstructed = f'{{"elements": [{elements_str}]}}'
                return json.loads(reconstructed)
        except Exception:
            pass
        
        logger.error(f"Could not parse JSON. Full response logged to logs/ directory")
        raise JSONParsingError(
            f"Failed to parse JSON from Claude response. "
            f"Response length: {len(text)} chars. Check logs/ directory for full output."
        )
    
    def _validate_and_normalize(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate and normalize the detection results.
        
        Args:
            data: Raw parsed JSON data.
            
        Returns:
            Validated and normalized data.
        """
        if "elements" not in data:
            logger.warning("Response missing 'elements' key, wrapping data")
            data = {"elements": []}
        
        for element in data["elements"]:
            element.setdefault("type", "unknown")
            element.setdefault("confidence", 0.5)
            element.setdefault("description", "No description available")
            element.setdefault("bounds", [0, 0, 100, 100])
            
            element["confidence"] = max(0.0, min(1.0, float(element["confidence"])))
            
            if not isinstance(element["bounds"], list) or len(element["bounds"]) != 4:
                logger.warning(f"Invalid bounds for {element['type']}, using default")
                element["bounds"] = [0, 0, 100, 100]
        
        return data
