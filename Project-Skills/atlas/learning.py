"""Curated links to GitHub topics. The atlas never queries GitHub at runtime."""
from functools import lru_cache
from pathlib import Path
import os
import re
import subprocess
from urllib.parse import quote

HERE = Path(__file__).resolve().parent
ROADMAP = Path(os.environ.get('OPS_ROADMAP', HERE.parents[2] / 'ops-roadmap'))
REF = 'refs/remotes/origin/main'
GITHUB = 'https://github.com/luozijian1990/ops-roadmap/blob/main/topics/'
GROUPS = {'L': 'pro', 'A': 'ai', 'O': 'org'}


def slug(title):
    # Only plain-text headings are used in the catalog. GitHub keeps each space.
    return re.sub(r'[^\w -]', '', title.lower()).replace(' ', '-')


def headings(text):
    fence = None
    for line in text.splitlines():
        if fence:
            if re.fullmatch(r' {0,3}' + fence[0] + '{' + str(len(fence)) + r',}\s*', line):
                fence = None
            continue
        marker = re.match(r' {0,3}(```+|~~~+)', line)
        if marker:
            fence = marker[1]
            continue
        match = re.match(r'^ {0,3}#{1,6}\s+(.+?)\s*$', line)
        if match:
            yield match[1]


def snapshot():
    if not (ROADMAP / '.git').exists():
        if 'OPS_ROADMAP' in os.environ:
            raise ValueError(f'OPS_ROADMAP 不是 Git 仓库: {ROADMAP}')
        print('未找到同级 ops-roadmap，跳过外部章节核对，使用已登记的标题。')
        return None
    return subprocess.check_output(
        ['git', '-C', ROADMAP, 'rev-parse', '--verify', REF], text=True
    ).strip()


@lru_cache(maxsize=None)
def read_headings(commit, path):
    note = subprocess.check_output(['git', '-C', ROADMAP, 'show',
                                    f'{commit}:topics/{path}']).decode('utf-8')
    return list(headings(note))


def attach(pages):
    commit = snapshot()
    refs = {}
    model = None
    for number, raw in enumerate((HERE/'learning-links.txt').read_text(encoding='utf-8').splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith('#'):
            continue
        where = f'learning-links.txt:{number}'
        if line.startswith('[') and line.endswith(']'):
            model = line[1:-1]
            if model not in pages:
                raise ValueError(f'{where} 未知模型 {model}')
            continue
        name, codes, path, heading = line.split(' | ')
        card = next((c for c in pages[model]['cards'] if c['name'] == name), None)
        if card is None or not re.fullmatch(r'(?:[a-z0-9-]+/)+[a-z0-9-]+\.md', path):
            raise ValueError(f'{where} 维度或笔记路径无效')
        anchor = slug(heading)
        if not anchor or re.search(r'[`*_\[\]<>]', heading):
            raise ValueError(f'{where} 仅支持普通文本标题')
        if commit:
            titles = read_headings(commit, path)
            if heading not in titles or sum(slug(t) == anchor for t in titles) != 1:
                raise ValueError(f'{where} 章节缺失或锚点不唯一: {path} / {heading}')
        topic = path.split('/')[-2]
        url = GITHUB + path + '#' + quote(anchor)
        if url not in refs:
            refs[url] = {'id': len(refs), 'topic': topic, 'heading': heading, 'url': url}
        note_id = refs[url]['id']
        for code in codes.split(','):
            if not re.fullmatch(r'L[1-4]?|A[1-5]|O[1-5]', code):
                raise ValueError(f'{where} 等级无效: {code}')
            track = GROUPS[code[0]]
            if track not in card:
                raise ValueError(f'{where} 无此等级体系')
            if code.startswith('O') and card[track][int(code[1])-1]=='原表未定义此等级':
                raise ValueError(f'{where} 原文未定义该组织等级')
            links = card.setdefault('notes', {}).setdefault(code, [])
            if note_id in links or len(links) >= 3:
                raise ValueError(f'{where} 重复或超过三个章节')
            links.append(note_id)
    if commit:
        print(f'ops-roadmap {commit[:7]}: {len(refs)} 个章节已核对')
    return list(refs.values())
