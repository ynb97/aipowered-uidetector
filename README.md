# Value at Void - UI Component Detector

AI-powered system for detecting UI components from screenshots using Claude 3.5 Sonnet.

## Architecture Overview

```
project-root/
│
├── app/
│   ├── __init__.py
│   │
│   ├── core/
│   │   ├── __init__.py
│   │   ├── config.py              # Environment settings and configuration
│   │   ├── exceptions.py          # Custom exception classes
│   │   └── helpers.py             # Utility functions (validation, storage)
│   │
│   ├── services/
│   │   ├── __init__.py
│   │   ├── vision_service.py      # Claude API integration and AI logic
│   │   └── image_service.py       # Image preprocessing utilities
│   │
│   ├── api/
│   │   ├── __init__.py
│   │   └── routes.py              # Flask API endpoints
│   │
│   └── main.py                    # Flask application factory
│
├── frontend/
│   └── app.py                     # Streamlit interactive UI
│
├── .streamlit/
│   └── config.toml                # Streamlit configuration (upload limits)
│
├── samples/                       # Auto-generated output files
│   ├── input_*.png
│   ├── output_*.json
│   └── annotated_*.png
│
├── logs/                          # Application logs
│
├── run.py                         # Application entry point
├── .env                           # Environment variables (not in git)
├── .env.example                   # Template for environment variables
├── .gitignore                     # Git ignore rules
├── requirements.txt               # Python dependencies
└── README.md                      # Project documentation
```

### Key Components
- **Flask Backend**: RESTful API
- **Claude Vision Service**: AI-powered UI analysis
- **Streamlit Frontend**: Interactive web interface
- **Modular Architecture**: SOLID principles, clean separation of concerns

## Why This Approach?

### Model Selection: Claude 4.5 Sonnet
- **Semantic Understanding**: Unlike YOLO models trained on general objects, Claude understands UI "purpose" (e.g., distinguishing a "Primary CTA" from a generic button)
- **Zero Training Required**: No need for labeled UI datasets (RICO, UI Automation)
- **Natural Language Descriptions**: Provides human-readable context about position and function
- **Bounding Box Capability**: Can return exact coordinates through careful prompting

### Trade-offs
| Aspect | Advantage | Limitation |
|--------|-----------|------------|
| **Accuracy** | High semantic accuracy on complex UIs | May struggle with very small icons |
| **Speed** | ~2-5s per image | Slower than local YOLO models |
| **Cost** | Pay-per-use API | $3-$15 per 1000 images |
| **Scalability** | No GPU infrastructure needed | API rate limits apply |


## Installation

### Prerequisites
- Python 3.13+
- Anthropic API Key

### Setup
```bash
# Clone repository
git clone <repo-url>
cd valueatvoid-uidetector

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env and add your ANTHROPIC_API_KEY

# Run backend(from root directory)
python -m app.main

# Run frontend(from root directory)
streamlit run frontend\app.py
```
## Limitations

- **Single-threaded processing**: Synchronous API calls block the server during image analysis
- **Memory constraints**: Large images (approaching 10MB) cause extended processing times
- **Bounding box accuracy**: Detection quality depends entirely on Claude's visual perception
- **Missing element relationships**: Doesn't understand parent-child hierarchy (e.g., navbar → button)
- **Limited export formats**: Only JSON and PNG outputs (no CSV, HTML, or accessibility reports)

## Future Improvements
- **Hybrid Pipeline**: Use YOLOv11 for initial region proposals, then Claude for classification
- **Caching Layer**: Redis cache for repeated screenshots
- **Batch Processing**: Queue-based system for analyzing multiple screenshots
- **Fine-tuned Model**: Train Florence-2 or Qwen2-VL on UI-specific datasets
- **Docker containerization**: with Kubernetes orchestration for auto-scaling