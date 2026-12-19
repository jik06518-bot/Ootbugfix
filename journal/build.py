"""Generate a standalone Persian planning booklet and UTF-8 checklist, without ROM data."""
import argparse
from base64 import b64encode
from hashlib import sha256
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DIGITS = str.maketrans('0123456789','۰۱۲۳۴۵۶۷۸۹')


def chapters(path):
    title = ''
    rows = []
    for line in path.read_text().splitlines():
        if line == '## پیشنهاد اجرای دفترچه':
            break
        if line.startswith('## '):
            if rows:
                yield [title, rows]
            title = line[3:]
            rows = []
        match = re.match(r'^(?:- \[ \] )?(\d+)\. (.+)',line)
        if match:
            rows.append([int(match[1]),match[2]])
    if rows:
        yield [title,rows]


def build(font, out):
    original = list(chapters(HERE/'INDEX.md'))
    more = list(chapters(ROOT/'radial/IDEAS.md'))
    latest = list(chapters(HERE/'PLAN.md'))
    ordered = original + more + latest
    if [n for title,rows in ordered for n,text in rows] != [i for i in range(1,119) if i != 69]:
        raise ValueError('Missing or duplicated entry')
    plan = (HERE/'PLAN.md').read_text()
    refs = re.findall(r'\[([^\]]+)\]\((https://www.nintendo.com/[^)]+)\)',plan)
    if len(refs) != 4:
        raise ValueError('Check sources')
    notice = 'این دفترچه برای انتخاب پیشنهادهاست. شمارهٔ ۲۲ در پچ آزمایشی ساخته شده و گزینه‌های ۷۷ تا ۱۱۸ تازه‌اند.'
    lines = ['دفترچهٔ سفر فارسی | فهرست ارتقاهای USA 1.2',notice]
    for title, rows in ordered:
        lines += ['', title] + [f'{str(n).translate(DIGITS)}. {text}' for n,text in rows]
    lines += ['', 'منابع رسمی ریمیک']+[f'{name}\n{url}' for name,url in refs]
    data = font.read_bytes()
    if sha256(data).hexdigest() != 'b986623e4ddef10755e04be39f8ea7bcb1dc08bfe8dd0aa6af395736f256ad4a':
        raise ValueError('Use the pinned Vazirmatn-Medium.ttf from the Persian tree')
    html = (HERE/'book.html.in').read_text()
    for key, value in [('CHAPTERS',latest+original+more),('REFS',refs)]:
        html = html.replace('@@'+key+'@@',json.dumps(value,ensure_ascii=False).replace('<',r'\u003c'))
    html = html.replace('@@FONT@@',b64encode(data).decode())
    html = html.replace('@@LICENSE@@',(ROOT/'OFL-Vazirmatn.txt').read_text())
    out.mkdir(exist_ok=True, parents=True)
    (out/'ootfa-book-fa.html').write_text(html,encoding='utf-8')
    (out/'ootfa-117-fa.txt').write_text('\n'.join(lines)+'\n',encoding='utf-8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('font', type=Path)
    parser.add_argument('out', type=Path)
    build(**vars(parser.parse_args()))
