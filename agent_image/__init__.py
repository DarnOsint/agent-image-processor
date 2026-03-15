"""Agent Image Processor — AI-powered image processing agent."""

from agent_image.processor import ImageProcessor
from agent_image.analyzer import ImageAnalyzer
from agent_image.watermark import WatermarkManager
from agent_image.batch import BatchProcessor
from agent_image.optimizer import ImageOptimizer
from agent_image.converter import FormatConverter

__version__ = "0.1.0"

__all__ = [
    "ImageProcessor",
    "ImageAnalyzer",
    "WatermarkManager",
    "BatchProcessor",
    "ImageOptimizer",
    "FormatConverter",
]
