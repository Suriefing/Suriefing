"""HTML → 일반 텍스트."""
import re

from bs4 import BeautifulSoup, Tag


def html_to_text(node: Tag | str) -> str:
    soup = BeautifulSoup(node, 'html.parser') if isinstance(node, str) else node
    for t in soup(['script', 'style']):
        t.decompose()
    for tr in soup.find_all('tr'):  # 표는 한 줄씩 ' | '로 이어 의미를 보존
        tr.replace_with(' | '.join(c.get_text(' ', strip=True) for c in tr.find_all(['td', 'th'])) + '\n')
    for br in soup.find_all('br'):
        br.replace_with('\n')
    for p in soup.find_all(['p', 'div', 'li']):
        p.append('\n')
    text = soup.get_text()
    text = text.replace('\xa0', ' ').replace('\u200b', '')
    text = re.sub(r'[ \t]+', ' ', text)
    text = re.sub(r'\s*\n\s*', '\n', text)
    return text.strip()
