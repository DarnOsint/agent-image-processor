## 💖 Support This Project — Donations Keep It Free!

If you find this project useful, please consider supporting its development. Your donations help keep this tool free and actively maintained.

**BTC:** `bc1pzwa89e05x3ym25729tdduc0t77ktpe2xf24mwlw6ryamx3dz6v9q478eul`

**SOL:** `DScse4Skd1JpW3sc7RrdMeJdZVkUpXw6X98B28Uv9Gmp`

---

# Agent Image Processor

An AI-powered image processing agent — resize, convert, compress, watermark, and analyze images.

## Features

- **Image Processing** — Resize, crop, rotate, convert formats, and compress images
- **Image Analysis** — Extract metadata, detect dominant colors, generate histograms, and get dimensions
- **Watermarking** — Add text or image watermarks with configurable opacity and position
- **Batch Processing** — Process entire directories with presets and progress tracking
- **Optimization** — Optimize images for web, thumbnails, strip metadata, and target specific file sizes
- **Format Conversion** — Convert between PNG, JPEG, WebP, AVIF, and more

## Installation

```bash
pip install -r requirements.txt
```

## Quick Start

```python
from agent_image.processor import ImageProcessor
from agent_image.analyzer import ImageAnalyzer

# Resize an image
processor = ImageProcessor("photo.jpg")
processor.resize(800, 600)
processor.save("photo_resized.jpg")

# Analyze an image
analyzer = ImageAnalyzer("photo.jpg")
metadata = analyzer.get_metadata()
colors = analyzer.detect_colors()
print(metadata)
```

## Modules

| Module | Class | Description |
|--------|-------|-------------|
| `processor` | `ImageProcessor` | Core image operations (resize, crop, rotate, convert, compress) |
| `analyzer` | `ImageAnalyzer` | Image analysis (metadata, colors, histogram, dimensions) |
| `watermark` | `WatermarkManager` | Text and image watermarks with opacity/position control |
| `batch` | `BatchProcessor` | Directory-level batch processing with presets |
| `optimizer` | `ImageOptimizer` | Web/thumbnail optimization and size targeting |
| `converter` | `FormatConverter` | Format conversion (PNG, JPEG, WebP, AVIF) |

## Examples

See the `examples/` directory for usage examples:

- `process_images.py` — Common image processing workflows
- `batch_resize.py` — Batch resize images in a directory

## License

MIT License — see [LICENSE](LICENSE) for details.
