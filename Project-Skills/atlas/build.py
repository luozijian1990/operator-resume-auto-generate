"""Build the self-contained capability atlas from the repository's Markdown."""
import json
import re
from pathlib import Path

import learning

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
LEVELS = {
    'org': '1 2 3 4 5',
    'pro': 'L0 L1 L2 L3 L4',
    'assist': 'L1 L2 L3 L4',
    'ai': 'A0 A1 A2 A3 A4 A5',
}
TRACK = {'1': 'org', 'L0': 'pro', 'L1': 'assist', 'A0': 'ai'}
SOURCES = {p.stem: p for folder in [ROOT, ROOT / 'modern']
           for p in folder.glob('*.md') if p.name != 'README.md'}


def row(line):
    return [re.sub(r'<br\s*/?>', '\n', x.strip(), flags=re.I).replace(r'\*', '*')
            for x in line.strip().strip('|').split('|')]


def read_model(path):
    text = path.read_text(encoding='utf-8')
    lines = text.splitlines()
    title = lines[0].removeprefix('# ') if path.parent != ROOT else {
        '指标':'各阶段度量指标','IaaS统一管控能力':'IaaS 统一管控能力','PaaS能力':'PaaS 能力'
    }.get(path.stem, path.stem)
    cards = {}
    for i, line in enumerate(lines):
        if not line.startswith('|') or row(line)[0] not in ('级别','个人等级','专业等级','AI 等级'):
            continue
        names = row(line)[1:]
        partial = path.stem == '构建与持续集成' and names == ['过程自动化']
        key = 'org' if partial else TRACK[row(lines[i+2])[0]]
        codes = LEVELS[key].split()
        rows = [row(x) for x in lines[i+2:i+2+len(codes)-int(partial)]]
        if partial:
            rows.insert(0, ['1', '原表未定义此等级'])
        if [r[0] for r in rows] != codes or any(len(r) != len(names)+1 for r in rows):
            raise ValueError(f'{path}:{i+1} 等级或列数不一致')
        for col, name in enumerate(names, 1):
            card = cards.setdefault(name, {'name': name})
            if key in card or any(not r[col] for r in rows):
                raise ValueError(f'{path}:{name} 内容缺失或重复')
            card[key] = [r[col] for r in rows]
    required = set(LEVELS) - ({'org'} if path.stem == '指标' else set())
    if not cards or any(set(c)-{'name'} != required for c in cards.values()):
        raise ValueError(f'{path} 矩阵不完整')
    intro = ''
    if path.parent != ROOT:
        intro = re.sub(r'\[([^]]+)\]\([^)]+\)',r'\1',lines[4].split('。')[0]) + '。'
    return dict(title=title, intro=intro, cards=list(cards.values()),
                source=path.relative_to(ROOT).as_posix())


def catalog():
    pages = {}
    for line in (HERE/'maps.txt').read_text(encoding='utf-8').splitlines():
        if not line or line.startswith('#'):
            continue
        if line.startswith('['):
            category = line[1:-1]
            continue
        slug, kind, caption, *nodes = line.split()
        if slug in pages or kind not in ('cluster','hub','flow','cycle'):
            raise ValueError(line)
        page = read_model(SOURCES[slug])
        size = len(page['cards'])
        order = list(range(size))
        if nodes and nodes[-1].isdigit():
            order = [int(j)-1 for j in nodes.pop()]
        if kind != 'cluster':
            if len(nodes) != size or sorted(order) != list(range(size)):
                raise ValueError(f'{slug} 检查节点和维度映射')
            cards = {c['name']: c for c in page['cards']}
            page['cards'] = []
            for node in nodes:
                name, art = node.split('=')
                card = cards.pop(name.replace('_', ' '))
                card['symbol'], card['label'] = art.split(':')
                page['cards'].append(card)
        elif [c['name'] for c in page['cards']] != [
                '集群架构','节点生命周期','etcd 治理','集群网络','调度与隔离','集群安全','故障自愈','多集群管理']:
            raise ValueError('Kubernetes 架构图映射需要更新')
        pages[slug] = dict(**page, category=category, kind=kind, caption=caption, order=order)
    if set(pages) != set(SOURCES):
        raise ValueError(set(pages) ^ set(SOURCES))
    return pages


def build():
    pages = catalog()
    overview = (ROOT/'README.md').read_text(encoding='utf-8')
    grading = overview.split('### AI 分级的必要条件')[1].split('## AI 辅助开发能力矩阵')[0]
    rules = re.findall(r'^\| (A[0-5]) \| (.+?) \|$', grading, re.M)
    if [code for code, _ in rules] != LEVELS['ai'].split():
        raise ValueError('AI 分级条件不完整')
    notes = learning.attach(pages)
    data = json.dumps(dict(pages=pages,notes=notes,rules=[r[1] for r in rules]), ensure_ascii=False,
                      indent=1).replace('<',r'\u003c')
    template = (HERE/'template.html.in').read_text(encoding='utf-8')
    if template.count('<!--ATLAS_DATA-->') != 1:
        raise ValueError('缺少唯一的数据区')
    (HERE/'index.html').write_text(template.replace('<!--ATLAS_DATA-->', data), encoding='utf-8')
    print(len(pages), 'models,', sum(len(p['cards']) for p in pages.values()), 'dimensions')


if __name__ == '__main__':
    build()
