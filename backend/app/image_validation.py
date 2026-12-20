"""Bounded in-memory image decoding and conservative quality checks."""

from io import BytesIO
import warnings

import cv2
import numpy as np
from PIL import Image, UnidentifiedImageError


ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}
MAX_IMAGE_PIXELS = 20_000_000
Image.MAX_IMAGE_PIXELS = MAX_IMAGE_PIXELS


class InvalidImage(ValueError):
    pass


def decode_image(data: bytes) -> Image.Image:
    if not data:
        raise InvalidImage("The uploaded file is empty.")
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(BytesIO(data)) as image:
                if image.format not in ALLOWED_FORMATS:
                    raise InvalidImage("Use a JPEG, PNG, or WebP image.")
                if image.width < 96 or image.height < 96:
                    raise InvalidImage("The image must be at least 96 by 96 pixels.")
                if image.width * image.height > MAX_IMAGE_PIXELS:
                    raise InvalidImage("The image dimensions are too large.")
                image.verify()
            with Image.open(BytesIO(data)) as image:
                return image.convert("RGB")
    except InvalidImage:
        raise
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError,
            Image.DecompressionBombWarning) as exc:
        raise InvalidImage("The uploaded file is not a valid supported image.") from exc


def image_quality_issue(image: Image.Image) -> str | None:
    width, height = image.size
    ratio = width / height
    if ratio < 0.25 or ratio > 4:
        return "Image dimensions are unusually narrow or wide."

    preview = image.convert("RGB")
    preview.thumbnail((256, 256))
    pixels = np.asarray(preview, dtype=np.float32)
    brightness = float(pixels.mean())
    if brightness < 18 or brightness > 240:
        return "The image is too dark or overexposed."

    gray = cv2.cvtColor(pixels.astype(np.uint8), cv2.COLOR_RGB2GRAY)
    if float(cv2.Laplacian(gray, cv2.CV_32F).var()) < 2:
        return "The image appears too blurry to assess."
    return None


def image_tensor(image: Image.Image):
    import torch

    resized = image.resize((224, 224), Image.Resampling.BILINEAR)
    pixels = np.asarray(resized, dtype=np.float32) / 255.0
    tensor = torch.from_numpy(pixels).permute(2, 0, 1)
    mean = torch.tensor([0.485, 0.456, 0.406]).view(3, 1, 1)
    std = torch.tensor([0.229, 0.224, 0.225]).view(3, 1, 1)
    return (tensor - mean) / std
