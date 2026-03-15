"""Batch image processing with presets and progress tracking."""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from pydantic import BaseModel, Field

from agent_image.processor import ImageProcessor, ProcessingOptions

SUPPORTED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".tiff", ".webp"}


class BatchResult(BaseModel):
    """Result of a single batch processing operation."""

    source: str
    output: str
    success: bool
    error: Optional[str] = None
    elapsed_ms: float = 0.0


class Preset(BaseModel):
    """A reusable processing preset."""

    name: str
    width: Optional[int] = None
    height: Optional[int] = None
    quality: int = Field(default=85, ge=1, le=100)
    output_format: Optional[str] = None


PRESETS: Dict[str, Preset] = {
    "web": Preset(name="web", width=1920, height=1080, quality=80, output_format="JPEG"),
    "thumbnail": Preset(name="thumbnail", width=300, height=300, quality=70, output_format="JPEG"),
    "social": Preset(name="social", width=1200, height=630, quality=85, output_format="PNG"),
}


class BatchProcessor:
    """Process entire directories of images with presets and progress tracking."""

    def __init__(self, options: Optional[ProcessingOptions] = None) -> None:
        self._options = options or ProcessingOptions()
        self._results: List[BatchResult] = []
        self._progress_callback: Optional[Callable[[int, int, str], None]] = None

    def progress(self, callback: Callable[[int, int, str], None]) -> "BatchProcessor":
        """Register a progress callback.

        Args:
            callback: A function receiving (current_index, total_count, current_file).
        """
        self._progress_callback = callback
        return self

    @property
    def results(self) -> List[BatchResult]:
        """Return the list of batch processing results."""
        return list(self._results)

    def process_directory(
        self,
        input_dir: str,
        output_dir: str,
        width: int = 800,
        height: int = 600,
        quality: int = 85,
        output_format: Optional[str] = None,
    ) -> List[BatchResult]:
        """Process all supported images in a directory.

        Args:
            input_dir: Source directory containing images.
            output_dir: Destination directory for processed images.
            width: Target width.
            height: Target height.
            quality: Output quality.
            output_format: Optional format override (e.g. 'JPEG', 'PNG').

        Returns:
            List of BatchResult objects.
        """
        src = Path(input_dir)
        dst = Path(output_dir)
        dst.mkdir(parents=True, exist_ok=True)

        if not src.is_dir():
            raise NotADirectoryError(f"Not a directory: {input_dir}")

        files = [f for f in sorted(src.iterdir()) if f.suffix.lower() in SUPPORTED_EXTENSIONS]
        self._results = []

        for idx, filepath in enumerate(files):
            if self._progress_callback:
                self._progress_callback(idx + 1, len(files), filepath.name)

            start = time.perf_counter()
            try:
                proc = ImageProcessor(str(filepath), self._options)
                proc.resize(width, height)

                if output_format:
                    proc.convert_format(output_format)
                    out_name = filepath.stem + "." + output_format.lower().replace("jpeg", "jpg")
                else:
                    out_name = filepath.name

                out_path = dst / out_name
                proc.save(str(out_path), quality=quality)
                elapsed = (time.perf_counter() - start) * 1000

                self._results.append(
                    BatchResult(source=str(filepath), output=str(out_path), success=True, elapsed_ms=round(elapsed, 2))
                )
            except Exception as exc:
                elapsed = (time.perf_counter() - start) * 1000
                self._results.append(
                    BatchResult(
                        source=str(filepath),
                        output="",
                        success=False,
                        error=str(exc),
                        elapsed_ms=round(elapsed, 2),
                    )
                )

        return self._results

    def apply_preset(self, preset_name: str, input_dir: str, output_dir: str) -> List[BatchResult]:
        """Apply a named preset to all images in a directory.

        Args:
            preset_name: Name of the preset ('web', 'thumbnail', 'social').
            input_dir: Source directory.
            output_dir: Destination directory.

        Returns:
            List of BatchResult objects.
        """
        if preset_name not in PRESETS:
            raise ValueError(f"Unknown preset '{preset_name}'. Available: {list(PRESETS.keys())}")

        preset = PRESETS[preset_name]
        return self.process_directory(
            input_dir=input_dir,
            output_dir=output_dir,
            width=preset.width or 800,
            height=preset.height or 600,
            quality=preset.quality,
            output_format=preset.output_format,
        )
