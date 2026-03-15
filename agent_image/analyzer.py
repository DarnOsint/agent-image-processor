"""Image analysis utilities."""

from __future__ import annotations

from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from PIL import Image
from PIL.ExifTags import TAGS
from pydantic import BaseModel, Field


class ImageMetadata(BaseModel):
    """Structured image metadata."""

    filename: str
    format: Optional[str] = None
    mode: str
    width: int
    height: int
    file_size_bytes: int = 0
    exif: Dict[str, Any] = Field(default_factory=dict)


class ColorInfo(BaseModel):
    """Information about a detected color."""

    rgb: Tuple[int, int, int]
    hex: str
    percentage: float


class ImageAnalyzer:
    """Analyze images: metadata, dominant colors, histograms, and dimensions."""

    def __init__(self, image_path: str) -> None:
        self._path = Path(image_path)
        if not self._path.exists():
            raise FileNotFoundError(f"Image not found: {image_path}")
        self._image = Image.open(self._path)

    def get_metadata(self) -> ImageMetadata:
        """Extract comprehensive metadata from the image.

        Returns:
            ImageMetadata with filename, format, mode, dimensions, file size, and EXIF data.
        """
        exif_data: Dict[str, Any] = {}
        raw_exif = self._image.getexif()
        if raw_exif:
            for tag_id, value in raw_exif.items():
                tag_name = TAGS.get(tag_id, str(tag_id))
                try:
                    exif_data[tag_name] = str(value)
                except Exception:
                    exif_data[tag_name] = repr(value)

        return ImageMetadata(
            filename=self._path.name,
            format=self._image.format,
            mode=self._image.mode,
            width=self._image.width,
            height=self._image.height,
            file_size_bytes=self._path.stat().st_size,
            exif=exif_data,
        )

    def detect_colors(self, num_colors: int = 5, sample_size: int = 1000) -> List[ColorInfo]:
        """Detect the most dominant colors in the image.

        Args:
            num_colors: Number of dominant colors to return.
            sample_size: Max pixels to sample for performance.

        Returns:
            List of ColorInfo objects sorted by dominance.
        """
        img = self._image.convert("RGB")

        # Down-sample for speed
        if img.width * img.height > sample_size:
            ratio = (sample_size / (img.width * img.height)) ** 0.5
            img = img.resize(
                (max(1, int(img.width * ratio)), max(1, int(img.height * ratio))),
                Image.Resampling.NEAREST,
            )

        # Quantize to reduce color space
        quantized = img.quantize(colors=num_colors, method=Image.Quantize.MEDIANCUT)
        palette = quantized.getpalette()
        if palette is None:
            return []

        pixel_counts = Counter(quantized.getdata())
        total_pixels = sum(pixel_counts.values())

        colors: List[ColorInfo] = []
        for idx, count in pixel_counts.most_common(num_colors):
            r, g, b = palette[idx * 3], palette[idx * 3 + 1], palette[idx * 3 + 2]
            colors.append(
                ColorInfo(
                    rgb=(r, g, b),
                    hex=f"#{r:02x}{g:02x}{b:02x}",
                    percentage=round(count / total_pixels * 100, 2),
                )
            )
        return colors

    def histogram(self) -> Dict[str, List[int]]:
        """Generate per-channel histogram data.

        Returns:
            Dict mapping channel names to lists of 256 intensity counts.
        """
        img = self._image.convert("RGB")
        hist = img.histogram()
        return {
            "red": hist[0:256],
            "green": hist[256:512],
            "blue": hist[512:768],
        }

    def get_dimensions(self) -> Tuple[int, int]:
        """Return the image dimensions as (width, height).

        Returns:
            Tuple of (width, height) in pixels.
        """
        return self._image.size
