from io import BytesIO

from PIL import Image, UnidentifiedImageError
import pytesseract
from pytesseract import TesseractNotFoundError


class OCRService:
    def extract_text(self, image_bytes: bytes) -> str:
        try:
            image = Image.open(BytesIO(image_bytes))
        except UnidentifiedImageError as exc:
            raise ValueError("无法识别图片格式。") from exc

        try:
            text = pytesseract.image_to_string(image, lang="eng+chi_sim")
        except TesseractNotFoundError as exc:
            raise ValueError(
                "系统未安装 tesseract 或 PATH 未配置。请先安装后重试：`brew install tesseract tesseract-lang`。"
            ) from exc
        return text.strip()
