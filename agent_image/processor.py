"""Core image processing operations."""

from __future__ import annotations

import io
from pathlib import Path
from typing import Optional, Tuple, Union

from PIL import Image
from pydantic import BaseModel, Field


class ProcessingOptions(BaseModel):
    """Configuration for image processing operations."""

    quality: int = Field(default=85, ge=1, le=100)
    resample: str = Field(default="LANCZOS")
    preserve_exif: bool = Field(default=False)


class ImageProcessor:
    """Handles core image processing: resize, crop, rotate, convert, and compress."""

    def __init__(self, image_path: Optional[str] = None, options: Optional[ProcessingOptions] = None) -> None:
        self.options = options or ProcessingOptions()
        self._image: Optional[Image.Image] = None
        self._source_path: Optional[Path] = None

        if image_path is not None:
            self.load(image_path)

    def load(self, image_path: str) -> "ImageProcessor":
        """Load an image from disk."""
        self._source_path = Path(image_path)
        if not self._source_path.exists():
            raise FileNotFoundError(f"Image not found: {image_path}")
        self._image = Image.open(self._source_path)
        return self

    @property
    def image(self) -> Image.Image:
        if self._image is None:
            raise RuntimeError("No image loaded. Call load() first.")
        return self._image

    def _resample_filter(self) -> Image.Resampling:
        mapping = {
            "NEAREST": Image.Resampling.NEAREST,
            "BOX": Image.Resampling.BOX,
            "BILINEAR": Image.Resampling.BILINEAR,
            "HAMMING": Image.Resampling.HAMMING,
            "BICUBIC": Image.Resampling.BICUBIC,
            "LANCZOS": Image.Resampling.LANCZOS,
        }
        return mapping.get(self.options.resample.upper(), Image.Resampling.LANCZOS)

    def resize(self, width: int, height: int, maintain_aspect: bool = True) -> "ImageProcessor":
        """Resize the image to the given dimensions.

        Args:
            width: Target width in pixels.
            height: Target height in pixels.
            maintain_aspect: If True, fit within the box while preserving aspect ratio.
        """
        if maintain_aspect:
            self._image = self.image.copy()
            self._image.thumbnail((width, height), self._resample_filter())
        else:
            self._image = self.image.resize((width, height), self._resample_filter())
        return self

    def crop(self, left: int, top: int, right: int, bottom: int) -> "ImageProcessor":
        """Crop the image to the given bounding box.

        Args:
            left: Left edge x-coordinate.
            top: Top edge y-coordinate.
            right: Right edge x-coordinate.
            bottom: Bottom edge y-coordinate.
        """
        self._image = self.image.crop((left, top, right, bottom))
        return self

    def rotate(self, degrees: float, expand: bool = True) -> "ImageProcessor":
        """Rotate the image by the given degrees counter-clockwise.

        Args:
            degrees: Rotation angle in degrees.
            expand: If True, expand the output to fit the rotated image.
        """
        self._image = self.image.rotate(degrees, resample=self._resample_filter(), expand=expand)
        return self

    def convert_format(self, target_format: str) -> "ImageProcessor":
        """Convert the image to a different format (handled on save).

        Args:
            target_format: Target format string (e.g. 'PNG', 'JPEG', 'WEBP').
        """
        target_format = target_format.upper()
        if target_format in ("JPEG", "JPG") and self.image.mode in ("RGBA", "P"):
            self._image = self.image.convert("RGB")
        return self

    def compress(self, quality: int = 75) -> bytes:
        """Compress the image and return the bytes.

        Args:
            quality: Compression quality (1-100).

        Returns:
            Compressed image as bytes.
        """
        buffer = io.BytesIO()
        fmt = self.image.format or "JPEG"
        save_kwargs: dict = {"format": fmt, "quality": quality}
        if fmt.upper() == "JPEG":
            save_kwargs["optimize"] = True
        img = self.image
        if fmt.upper() in ("JPEG", "JPG") and img.mode in ("RGBA", "P"):
            img = img.convert("RGB")
        img.save(buffer, **save_kwargs)
        return buffer.getvalue()

    def save(self, output_path: str, quality: Optional[int] = None) -> Path:
        """Save the current image to disk.

        Args:
            output_path: Destination file path.
            quality: Optional quality override.

        Returns:
            Path to the saved file.
        """
        dest = Path(output_path)
        dest.parent.mkdir(parents=True, exist_ok=True)
        q = quality or self.options.quality
        fmt = dest.suffix.lstrip(".").upper()
        if fmt == "JPG":
            fmt = "JPEG"

        img = self.image
        if fmt in ("JPEG",) and img.mode in ("RGBA", "P"):
            img = img.convert("RGB")

        save_kwargs: dict = {"format": fmt, "quality": q}
        if fmt == "JPEG":
            save_kwargs["optimize"] = True

        img.save(dest, **save_kwargs)
        return dest
