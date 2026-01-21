"""Flask application entry point."""

import logging
import os
from flask import Flask
from app.core.config import settings

# Configure logging
logging.basicConfig(
    level=logging.DEBUG if settings.DEBUG else logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


def create_app() -> Flask:
    """
    Application factory pattern.
    
    Returns:
        Configured Flask application instance.
    """
    app = Flask(__name__)
    
    # Load configuration
    app.config['DEBUG'] = settings.DEBUG
    app.config['JSON_SORT_KEYS'] = False
    app.config['MAX_CONTENT_LENGTH'] = 10 * 1024 * 1024  # 10MB max upload
    
    logger.info("Flask application initialized")
    logger.info(f"Debug mode: {settings.DEBUG}")
    logger.info(f"Model: {settings.MODEL_NAME}")
    
    # Register routes
    from app.api.routes import register_routes
    register_routes(app)
    logger.info("Routes registered successfully")
    
    # Create necessary directories
    os.makedirs("samples", exist_ok=True)
    os.makedirs("logs", exist_ok=True)
    logger.info("Created samples/ and logs/ directories")
    
    return app


if __name__ == '__main__':
    app = create_app()
    
    logger.info("=" * 60)
    logger.info("Starting Flask development server")
    logger.info("=" * 60)
    logger.info("Server: http://localhost:5000")
    logger.info("Available endpoints:")
    logger.info("  POST /detect-ui-elements - Detect UI components")
    logger.info("=" * 60)
    
    app.run(
        host='0.0.0.0',
        port=5000,
        debug=settings.DEBUG
    )
