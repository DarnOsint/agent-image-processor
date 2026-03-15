"""Image optimization utilities."""

from __future__ import annotations

import io
from pathlib import Path
from typing import Optional

from PIL import Image
from pydantic import BaseModel, Field


class OptimizationResult(BaseModel):
    """Result of an optimization operation."""

    original_size: int
    optimized_size: int
    savings_percent: float
    output_path: str


class ImageOptimizer:
    """Optimize images for web, thumbnails, metadata stripping, and target file sizes."""

    def __init__(self, image_path: str) -> None:
        self._path = Path(image_path)
        if not self._path.exists():
            raise FileNotFoundError(f"Image not found: {image_path}")
        self._image = Image.open(self._path)
        self._original_size = self._path.stat().st_size

    def optimize_web(self, output_path: str, max_width: int = 1920, quality: int = 80) -> OptimizationResult:
        """Optimize an image for web display.

        Args:
            output_path: Destination file path.
            max_width: Maximum width; image is down-scaled if wider.
            quality: JPEG/WebP quality level.

        Returns:
            OptimizationResult with size comparison.
        """
        img = self._image.copy()
        if img.width > max_width:
            ratio = max_width / img.width
            new_height = int(img.height * ratio)
            img = img.resize((max_width, new_height), Image.Resampling.LANCZOS)

        dest = Path(output_path)
        dest.parent.mkdir(parents=True, exist_ok=True)

        if img.mode in ("RGBA", "P"):
            img = img.convert("RGB")

        img.save(dest, format="JPEG", quality=quality, optimize=True)
        new_size = dest.stat().st_size
        savings = round((1 - new_size / self._original_size) * 100, 2) if self._original_size else 0.0

        return OptimizationResult(
            original_size=self._original_size,
            optimized_size=new_size,
            savings_percent=savings,
            output_path=str(dest),
        )

    def optimize_thumbnail(
        self, output_path: str, size: int = 300, quality: int = 70
    ) -> OptimizationResult:
        """Create an optimized thumbnail.

        Args:
            output_path: Destination file path.
            size: Maximum dimension (width or height).
            quality: Output quality.

        Returns:
            OptimizationResult with size comparison.
        """
        img = self._image.copy()
        img.thumbnail((size, size), Image.Resampling.LANCZOS)

        dest = Path(output_path)
        dest.parent.mkdir(parents=True, exist_ok=True)

        if img.mode in ("RGBA", "P"):
            img = img.convert("RGB")

        img.save(dest, format="JPEG", quality=quality, optimize=True)
        new_size = dest.stat().st_size

        return OptimizationResult(
            original_size=self._original_size,
            optimized_size=new_size,
            savings_percent=round((1 - new_size / self._original_size) * 100, 2) if self._original_size else 0.0,
            output_path=str(dest),
        )

    def strip_metadata(self, output_path: str) -> OptimizationResult:
        """Save the image without any EXIF or metadata.

        Args:
            output_path: Destination file path.

        Returns:
            OptimizationResult with size comparison.
        """
        img = self._image.copy()
        dest = Path(output_path)
        dest.parent.mkdir(parents=True, exist_ok=True)

        clean = Image.new(img.mode, img.size)
        clean.putdata(list(img.getdata()))

        fmt = dest.suffix.lstrip(".").upper()
        if fmt == "JPG":
            fmt = "JPEG"
        if fmt in ("JPEG",) and clean.mode in ("RGBA", "P"):
            clean = clean.convert("RGB")

        clean.save(dest, format=fmt)
        new_size = dest.stat().st_size

        return OptimizationResult(
            original_size=self._original_size,
            optimized_size=new_size,
            savings_percent=round((1 - new_size / self._original_size) * 100, 2) if self._original_size else 0.0,
            output_path=str(dest),
        )

    def target_size(self, output_path: str, target_kb: int, min_quality: int = 10) -> OptimizationResult:
        """Compress the image to fit within a target file size.

        Uses binary search on quality to find the best quality that fits.

        Args:
            output_path: Destination file path.
            target_kb: Target file size in kilobytes.
            min_quality: Minimum acceptable quality level.

        Returns:
            OptimizationResult with size comparison.
        """
        target_bytes = target_kb * 1024
        img = self._image.copy()
        if img.mode in ("RGBA", "P"):
            img = img.convert("RGB")

        lo, hi = min_quality, 95
        best_data: Optional[bytes] = None

        while lo <= hi:
            mid = (lo + hi) // 2
            buffer = io.BytesIO()
            img.save(buffer, format="JPEG", quality=mid, optimize=True)
            data = buffer.getvalue()

            if len(data) <= target_bytes:
                best_data = data
                lo = mid + 1
            else:
                hi = mid - 1

        if best_data is None:
            # Even at min quality it's too large — save at min quality anyway
            buffer = io.BytesIO()
            img.save(buffer, format="JPEG", quality=min_quality, optimize=True)
            best_data = buffer.getvalue()

        dest = Path(output_path)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(best_data)

        return OptimizationResult(
            original_size=self._original_size,
            optimized_size=len(best_data),
            savings_percent=round((1 - len(best_data) / self._original_size) * 100, 2) if self._original_size else 0.0,
            output_path=str(dest),
        )
