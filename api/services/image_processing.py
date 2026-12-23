
import logging
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageOps
from django.core.files.base import ContentFile


logger = logging.getLogger(__name__)


IMAGE_SIZES = {
    "thumbnail": (480, 360),
    "medium": (1200, 900),
    "large": (2000, 1500),
}

WEBP_QUALITY = 82


def generate_image_variants(property_image):
    """
    Generate optimized WebP versions of a PropertyImage.

    Keeps the original image unchanged.
    Generates all variants before replacing existing files.
    """

    if not property_image.image:
        return

    image_file = property_image.image

    # Keep references to existing files.
    old_files = {}
    new_files = {}

    for field_name in IMAGE_SIZES:
        field = getattr(property_image, field_name)
        old_files[field_name] = field.name if field else None

    try:
        image_file.open("rb")

        with Image.open(image_file) as original:
            image = ImageOps.exif_transpose(original)
            image.load()

            # Handle transparency and WebP compatibility.
            has_alpha = (
                "A" in image.getbands()
                or "transparency" in image.info
            )

            normalized = image.convert(
                "RGBA" if has_alpha else "RGB"
            )

            try:
                original_name = Path(image_file.name).stem

                icc_profile = image.info.get("icc_profile")

                # Generate every variant in memory first.
                generated = {}

                for field_name, dimensions in IMAGE_SIZES.items():
                    optimized = normalized.copy()

                    try:
                        optimized.thumbnail(
                            dimensions,
                            Image.Resampling.LANCZOS
                        )

                        output = BytesIO()

                        save_options = {
                            "format": "WEBP",
                            "quality": WEBP_QUALITY,
                            "method": 6,
                        }

                        if icc_profile:
                            save_options["icc_profile"] = icc_profile

                        optimized.save(output, **save_options)

                        generated[field_name] = (
                            f"{original_name}_{field_name}.webp",
                            output.getvalue()
                        )

                        output.close()

                    finally:
                        optimized.close()

            finally:
                normalized.close()

        # Save new files without deleting old ones.
        for field_name, (filename, content) in generated.items():
            field = getattr(property_image, field_name)

            field.save(
                filename,
                ContentFile(content),
                save=False
            )

            new_files[field_name] = field.name

        # Update database only after all files are generated.
        property_image.save(
            update_fields=list(IMAGE_SIZES.keys())
        )

    except Exception:
        # Remove newly generated files if something failed.
        for field_name, new_name in new_files.items():
            if new_name:
                field = getattr(property_image, field_name)

                try:
                    field.storage.delete(new_name)
                except Exception:
                    logger.exception(
                        "Failed to clean up generated image: %s",
                        new_name
                    )

        # Restore previous field references in memory.
        for field_name, old_name in old_files.items():
            getattr(property_image, field_name).name = old_name

        logger.exception(
            "Image processing failed for PropertyImage ID %s",
            property_image.pk
        )

        raise

    finally:
        image_file.close()

    # Delete old variants only after successful database update.
    for field_name, old_name in old_files.items():
        new_name = new_files.get(field_name)

        if old_name and old_name != new_name:
            field = getattr(property_image, field_name)

            try:
                field.storage.delete(old_name)
            except Exception:
                logger.exception(
                    "Failed to delete old image variant: %s",
                    old_name
                )

