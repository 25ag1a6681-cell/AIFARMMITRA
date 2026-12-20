from PIL import Image, ImageDraw

from backend.app.image_validation import image_quality_issue, image_tensor


def test_image_quality_checks_detect_blur_and_low_light():
    blurred = Image.new("RGB", (160, 160), (128, 128, 128))
    dark = Image.new("RGB", (160, 160), "black")
    assert image_quality_issue(blurred) == "The image appears too blurry to assess."
    assert image_quality_issue(dark) == "The image is too dark or overexposed."


def test_image_quality_accepts_a_clear_well_lit_image_and_preprocesses_it():
    image = Image.new("RGB", (160, 160), "white")
    draw = ImageDraw.Draw(image)
    for x in range(0, 160, 16):
        for y in range(0, 160, 16):
            if (x + y) % 32 == 0:
                draw.rectangle((x, y, x + 8, y + 8), fill=(20, 140, 50))
    assert image_quality_issue(image) is None
    assert tuple(image_tensor(image).shape) == (3, 224, 224)
