"""Streamlit frontend for UI component detection."""

import base64
import io
import logging
import streamlit as st
import requests
from PIL import Image, ImageDraw

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

BACKEND_URL = "http://localhost:5000"

st.set_page_config(
    page_title="Value at Void - UI Detector",
    page_icon="🎨",
    layout="wide"
)


def encode_image(image: Image.Image) -> str:
    """Encode PIL Image to base64 string."""
    buffered = io.BytesIO()
    image.save(buffered, format="PNG")
    return base64.b64encode(buffered.getvalue()).decode()


def draw_bounding_boxes(image: Image.Image, elements: list) -> Image.Image:
    """Draw bounding boxes on image using coordinates."""
    img_copy = image.copy()
    draw = ImageDraw.Draw(img_copy)
    width, height = img_copy.size
    
    colors = [
        "#FF0000", "#0000FF", "#00FF00", "#FF8C00", "#800080", 
        "#00FFFF", "#FF00FF", "#FFD700"
    ]
    
    for idx, element in enumerate(elements):
        bounds = element["bounds"]
        color = colors[idx % len(colors)]
        
        xmin, ymin, xmax, ymax = [int(x) for x in bounds]
        
        xmin = max(0, min(xmin, width))
        ymin = max(0, min(ymin, height))
        xmax = max(0, min(xmax, width))
        ymax = max(0, min(ymax, height))
        
        draw.rectangle([xmin, ymin, xmax, ymax], outline=color, width=4)
        
        label = f"{idx+1}. {element['type']} ({element['confidence']:.0%})"
        label_y = ymin - 20 if ymin > 20 else ymin + 2
        
        bbox = draw.textbbox((xmin, label_y), label)
        draw.rectangle(bbox, fill=color)
        draw.text((xmin + 2, label_y + 2), label, fill="white")
    
    return img_copy


def process_detection(image: Image.Image = None, image_url: str = None):
    """Process UI detection for either uploaded image or URL."""
    try:
        # Prepare request payload
        if image:
            base64_image = encode_image(image)
            payload = {"image": base64_image}
            source_text = "uploaded image"
        elif image_url:
            payload = {"image_url": image_url}
            source_text = f"URL: {image_url}"
        else:
            st.error("No image provided")
            return
        
        # Call backend API
        with st.spinner("🤖 AI is analyzing the UI..."):
            response = requests.post(
                f"{BACKEND_URL}/detect-ui-elements",
                json=payload,
                timeout=60
            )
            response.raise_for_status()
            
            data = response.json()
            elements = data.get("elements", [])
            
            if not elements:
                st.warning("No UI components detected in the image.")
                return
            
            st.success(f"✅ Detected {len(elements)} UI components from {source_text}!")
            
            # Get analyzed image
            analyzed_image_b64 = data.get("analyzed_image")
            if analyzed_image_b64:
                analyzed_image_bytes = base64.b64decode(analyzed_image_b64)
                analyzed_image = Image.open(io.BytesIO(analyzed_image_bytes))
            else:
                analyzed_image = image
            
            # Get dimensions
            dims = data.get("analyzed_dimensions", {})
            analyzed_w = dims.get("width", analyzed_image.width)
            analyzed_h = dims.get("height", analyzed_image.height)
            
            st.info(f"📐 Analyzed at {analyzed_w}x{analyzed_h}px")
            
            # Display results
            tab1, tab2, tab3 = st.tabs(["📊 Visual Results", "📋 Component Details", "💾 JSON Output"])
            
            with tab1:
                st.subheader("Detected Components (Bounding Boxes)")
                annotated_image = draw_bounding_boxes(analyzed_image, elements)
                result_width = min(annotated_image.width, 800)
                st.image(annotated_image, width=result_width)
            
            with tab2:
                st.subheader("Component Analysis")
                for idx, element in enumerate(elements, 1):
                    with st.expander(f"{idx}. {element['type'].upper()} (Confidence: {element['confidence']:.1%})"):
                        st.markdown(f"**Type:** `{element['type']}`")
                        st.markdown(f"**Confidence:** {element['confidence']:.2%}")
                        st.markdown(f"**Description:** {element['description']}")
                        st.markdown(f"**Bounds:** `{element['bounds']}`")
            
            with tab3:
                st.subheader("Raw JSON Response")
                display_data = {k: v for k, v in data.items() if k != "analyzed_image"}
                st.json(display_data)
                st.download_button(
                    label="📥 Download JSON",
                    data=str(display_data),
                    file_name="ui_detection_output.json",
                    mime="application/json"
                )
    
    except requests.exceptions.ConnectionError:
        st.error("❌ Cannot connect to backend. Please ensure the Flask server is running on port 5000.")
    except requests.exceptions.Timeout:
        st.error("⏱️ Request timed out. The image may be too large.")
    except requests.exceptions.HTTPError as e:
        error_detail = e.response.json().get("details", e.response.text) if e.response else str(e)
        st.error(f"❌ API Error: {error_detail}")
    except Exception as e:
        st.error(f"❌ Unexpected error: {str(e)}")
        logger.exception("Error during detection")


def main():
    """Main Streamlit application."""
    
    st.title("🎨 Value at Void - UI Component Detector")
    st.markdown("Upload a UI screenshot or provide an image URL to automatically detect and analyze components using AI-powered vision analysis.")
    
    with st.sidebar:
        st.header("About")
        st.info("This system uses Claude 3.5 Sonnet to analyze UI screenshots and identify components with precise bounding boxes and descriptions.")
        st.header("Features")
        st.markdown("""
        - ✅ Semantic UI understanding
        - ✅ Precise bounding boxes
        - ✅ Confidence scores
        - ✅ Detailed descriptions
        - ✅ Position-aware analysis
        - ✅ URL and file upload support
        """)
    
    # Input method selection
    input_method = st.radio(
        "Choose input method:",
        ["Upload File", "Image URL"],
        horizontal=True
    )
    
    if input_method == "Upload File":
        uploaded_file = st.file_uploader(
            "Upload UI Screenshot", 
            type=["png", "jpg", "jpeg"], 
            help="Supported formats: PNG, JPG, JPEG"
        )
        
        if uploaded_file:
            original_image = Image.open(uploaded_file)
            st.subheader("📸 Uploaded Screenshot")
            display_width = min(original_image.width, 800)
            st.image(original_image, width=display_width)
            st.caption(f"Original size: {original_image.width}x{original_image.height}px")
            
            if st.button("🔍 Detect UI Components", type="primary"):
                process_detection(image=original_image)
    
    else:  # Image URL
        image_url = st.text_input(
            "Enter Image URL:",
            placeholder="https://example.com/screenshot.png",
            help="Enter a direct link to a PNG, JPG, or JPEG image"
        )
        
        if image_url:
            # Validate URL format
            if not image_url.startswith(('http://', 'https://')):
                st.warning("⚠️ URL must start with http:// or https://")
            else:
                # Preview button first
                if st.button("👁️ Preview Image", key="preview_btn"):
                    try:
                        with st.spinner("Loading image preview..."):
                            response = requests.get(image_url, timeout=10)
                            response.raise_for_status()
                            preview_image = Image.open(io.BytesIO(response.content))
                            
                            st.subheader("📸 Image Preview")
                            display_width = min(preview_image.width, 800)
                            st.image(preview_image, width=display_width)
                            st.caption(f"Size: {preview_image.width}x{preview_image.height}px")
                    except Exception as e:
                        st.error(f"Failed to load image: {str(e)}")
                
                # Detect button below preview
                st.markdown("---")  # Visual separator
                if st.button("🔍 Detect UI Components", type="primary", key="detect_btn"):
                    process_detection(image_url=image_url)



if __name__ == "__main__":
    main()
