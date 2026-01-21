"""Custom exception classes for the application."""


class VisionServiceError(Exception):
    """Raised when AI vision service fails."""
    pass


class ImageProcessingError(Exception):
    """Raised when image processing operations fail."""
    pass


class InvalidImageFormatError(Exception):
    """Raised when image format is not supported."""
    pass


class JSONParsingError(Exception):
    """Raised when model response cannot be parsed as JSON."""
    pass
