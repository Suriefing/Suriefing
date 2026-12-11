# og-image.png(1200x630) 생성: python scripts/make-og-image.py node_modules/pretendard/dist/public/static static/og-image.png  (Pillow 필요)
import sys
from PIL import Image, ImageDraw, ImageFont
font_dir, out = sys.argv[1], sys.argv[2]
S = 2  # 2배로 그린 뒤 줄여서 가장자리를 부드럽게
W, H = 1200 * S, 630 * S
NAVY, CYAN, WHITE = (26, 43, 76), (18, 184, 214), (255, 255, 255)
img = Image.new('RGB', (W, H), NAVY)
d = ImageDraw.Draw(img)

# 로고 마크 (logo.svg 의 S 획 + 점, viewBox 40 → 배율 k)
k = 7.2 * S
ox, oy = 35 * S, (H - 40 * k) / 2
pts = [(25.3, 9.4), (12.9, 16.5), (27.1, 23.5), (14.7, 30.6)]
P = [(ox + x * k, oy + y * k) for x, y in pts]
w = int(6 * k)
d.line(P, fill=WHITE, width=w, joint='curve')
for x, y in P:
    d.ellipse([x - w / 2, y - w / 2, x + w / 2, y + w / 2], fill=WHITE)
cx, cy = P[0]
r = 3 * k
d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=CYAN)

title = ImageFont.truetype(f'{font_dir}/Pretendard-Bold.otf', 104 * S)
sub = ImageFont.truetype(f'{font_dir}/Pretendard-Medium.otf', 40 * S)
tx = ox + 40 * k + 70 * S
d.text((tx, H / 2 - 18 * S), 'Suriefing', font=title, fill=WHITE, anchor='ls')
d.text((tx, H / 2 + 62 * S), '흩어진 수원대 공지를 한곳에, 한 줄 요약으로', font=sub, fill=(196, 204, 219), anchor='ls')
img.resize((1200, 630), Image.LANCZOS).save(out, optimize=True)
print('ok')
