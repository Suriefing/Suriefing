"""공지 본문 이미지: 주소 추출 → 내려받기 → AI 에 보낼 형태로 변환. 이미지에만 일정이 있는 공지를 분석하기 위한 것이다."""
import base64
from urllib.parse import urljoin

from bs4 import BeautifulSoup, Tag

from suriefing.crawler.ai.base import AiImage
from suriefing.crawler.http import Fetcher
from suriefing.shared.config import settings
from suriefing.shared.logger import getLogger

logger = getLogger(__name__)

MAX_IMAGE_BYTES = 5 * 1024 * 1024     # Claude 는 이미지 한 장 5MB 까지
MAX_TOTAL_BYTES = 24 * 1024 * 1024    # 요청 하나 32MB 한도 안에서 base64 부풀림(약 4/3)을 감안
API_MAX_IMAGES = 100                  # Claude 요청당 이미지 한도


def extract_image_urls(node: Tag | str, base_url: str) -> list[str]:
    """본문 영역의 <img> 주소(절대 주소, 중복 제거, 순서 유지). data: 이미지와 주소 없는 태그는 뺀다."""
    soup = BeautifulSoup(node, 'html.parser') if isinstance(node, str) else node
    urls: list[str] = []
    for img in soup.find_all('img'):
        src = (img.get('src') or '').strip()
        if not src or src.startswith('data:'):
            continue
        url = urljoin(base_url, src)
        if url not in urls:
            urls.append(url)
    return urls


def sniff_media_type(data: bytes) -> str | None:
    """파일 머리 바이트로 형식을 판별한다(서버의 Content-Type 은 믿지 않는다). Claude 가 받는 4종만 허용."""
    if data[:8] == b'\x89PNG\r\n\x1a\n':
        return 'image/png'
    if data[:3] == b'\xff\xd8\xff':
        return 'image/jpeg'
    if data[:6] in (b'GIF87a', b'GIF89a'):
        return 'image/gif'
    if data[:4] == b'RIFF' and data[8:12] == b'WEBP':
        return 'image/webp'
    return None


def collect_images(fetcher: Fetcher, urls: list[str]) -> list[AiImage]:
    """주소 순서대로 내려받아 AI 에 보낼 이미지로 만든다. 못 받거나 작거나(아이콘) 형식·크기가 맞지 않는 것은 건너뛴다.
    AI_MAX_IMAGES(0 이면 제한 없음, 단 Claude 한도 100장)만큼만 쓴다."""
    if not settings.ai_use_images:
        return []
    limit = min(settings.ai_max_images or API_MAX_IMAGES, API_MAX_IMAGES)
    images: list[AiImage] = []
    total = 0
    for url in urls:
        if len(images) >= limit:
            break
        try:
            data = fetcher.get(url).content
        except Exception as e:   # 이미지 하나를 못 받아도 나머지와 텍스트로 분석한다
            logger.warning('이미지 수집 실패 (%s): %s', url, e)
            continue
        media_type = sniff_media_type(data)
        if media_type is None or len(data) < settings.ai_image_min_bytes or len(data) > MAX_IMAGE_BYTES:
            logger.info('이미지 건너뜀 (형식=%s, %d바이트): %s', media_type, len(data), url)
            continue
        if total + len(data) > MAX_TOTAL_BYTES:
            logger.info('이미지 총 용량 한도로 나머지는 건너뜀: %s', url)
            break
        total += len(data)
        images.append(AiImage(media_type=media_type, data=base64.b64encode(data).decode()))
    return images
