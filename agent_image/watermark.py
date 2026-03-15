"""Watermarking tools for images."""

from __future__ import annotations

from pathlib import Path
from typing import Optional, Tuple

from PIL import Image, ImageDraw, ImageFont
from pydantic import BaseModel, Field


class WatermarkConfig(BaseModel):
    """Watermark configuration."""

    opacity: float = Field(default=0.5, ge=0.0, le=1.0)
    position: str = Field(default="bottom-right")  # top-left, top-right, bottom-left, bottom-right, center


class WatermarkManager:
    """Add text or image watermarks with configurable opacity and position."""

    POSITIONS = ("top-left", "top-right", "bottom-left", "bottom-right", "center")

    def __init__(self, image_path: str, config: Optional[WatermarkConfig] = None) -> None:
        self._path = Path(image_path)
        if not self._path.exists():
            raise FileNotFoundError(f"Image not found: {image_path}")
        self._image = Image.open(self._path).convert("RGBA")
        self._config = config or WatermarkConfig()

    def set_opacity(self, opacity: float) -> "WatermarkManager":
        """Set watermark opacity (0.0 to 1.0).

        Args:
            opacity: Transparency level where 0.0 is fully transparent and 1.0 is fully opaque.
        """
        self._config.opacity = max(0.0, min(1.0, opacity))
        return self

    def set_position(self, position: str) -> "WatermarkManager":
        """Set watermark position.

        Args:
            position: One of 'top-left', 'top-right', 'bottom-left', 'bottom-right', 'center'.
        """
        if position not in self.POSITIONS:
            raise ValueError(f"Invalid position '{position}'. Choose from {self.POSITIONS}")
        self._config.position = position
        return self

    def _calculate_position(
        self, base_size: Tuple[int, int], overlay_size: Tuple[int, int], margin: int = 10
    ) -> Tuple[int, int]:
        """Calculate the (x, y) position for the watermark overlay."""
        bw, bh = base_size
        ow, oh = overlay_size
        positions = {
            "top-left": (margin, margin),
            "top-right": (bw - ow - margin, margin),
            "bottom-left": (margin, bh - oh - margin),
            "bottom-right": (bw - ow - margin, bh - oh - margin),
            "center": ((bw - ow) // 2, (bh - oh) // 2),
        }
        return positions[self._config.position]

    def add_text(
        self,
        text: str,
        font_size: int = 36,
        color: Tuple[int, int, int] = (255, 255, 255),
    ) -> "WatermarkManager":
        """Add a text watermark to the image.

        Args:
            text: Watermark text string.
            font_size: Font size in pixels.
            color: RGB color tuple for the text.
        """
        txt_layer = Image.new("RGBA", self._image.size, (0, 0, 0, 0))
        draw = ImageDraw.Draw(txt_layer)

        try:
            font = ImageFont.truetype("arial.ttf", font_size)
        except (OSError, IOError):
            font = ImageFont.load_default()

        bbox = draw.textbbox((0, 0), text, font=font)
        text_size = (bbox[2] - bbox[0], bbox[3] - bbox[1])
        pos = self._calculate_position(self._image.size, text_size)

        alpha = int(self._config.opacity * 255)
        draw.text(pos, text, fill=(*color, alpha), font=font)

        self._image = Image.alpha_composite(self._image, txt_layer)
        return self

    def add_image(self, watermark_path: str, scale: float = 0.2) -> "WatermarkManager":
        """Add an image watermark (e.g. a logo) to the image.

        Args:
            watermark_path: Path to the watermark image file.
            scale: Scale factor relative to the base image width.
        """
        wm_path = Path(watermark_path)
        if not wm_path.exists():
            raise FileNotFoundError(f"Watermark image not found: {watermark_path}")

        wm = Image.open(wm_path).convert("RGBA")

        # Scale watermark
        new_width = int(self._image.width * scale)
        aspect = wm.height / wm.width
        new_height = int(new_width * aspect)
        wm = wm.resize((new_width, new_height), Image.Resampling.LANCZOS)

        # Apply opacity
        alpha = wm.getchannel("A")
        alpha = alpha.point(lambda p: int(p * self._config.opacity))
        wm.putalpha(alpha)

        pos = self._calculate_position(self._image.size, wm.size)

        layer = Image.new("RGBA", self._image.size, (0, 0, 0, 0))
        layer.paste(wm, pos)
        self._image = Image.alpha_composite(self._image, layer)
        return self

    def save(self, output_path: str) -> Path:
        """Save the watermarked image.

        Args:
            output_path: Destination file path.

        Returns:
            Path to the saved file.
        """
        dest = Path(output_path)
        dest.parent.mkdir(parents=True, exist_ok=True)
        fmt = dest.suffix.lstrip(".").upper()
        if fmt in ("JPG", "JPEG"):
            self._image.convert("RGB").save(dest, format="JPEG", quality=95)
        else:
            self._image.save(dest)
        return dest
