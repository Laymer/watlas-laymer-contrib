from pathlib import Path
from zipfile import ZipFile

root = Path('dist')
for path in root.rglob('*'):
    if path.is_symlink():
        raise ValueError(f'Unexpected link in release: {path}')

sources = {str(path.relative_to('addon')): path for path in Path('addon/WarriorAtlas').iterdir()}
with ZipFile(root / 'assets/WarriorAtlas.zip') as archive:
    assert sorted(archive.namelist()) == sorted(sources), 'Unexpected addon archive entries'
    for name, path in sources.items():
        assert archive.read(name) == path.read_bytes(), f'Archive differs from {path}'

# Compare the shipped payload as a consumer would see it, including branch targets.
import json
import re
from build_guide import ARCHIVE, NAME, ROUTE, GROUP

route = json.loads(ROUTE.read_text())
chapters = route['chapters']
names = {c['id']: c['name'] for c in chapters}
assert len(names) == len(chapters)
seen = set()
with ZipFile(ARCHIVE) as archive:
    toc = f'{NAME}/{NAME}.toc'
    assert sorted(archive.namelist()) == sorted([toc, f'{NAME}/Guides.lua', f'{NAME}/Finish.lua'])
    assert archive.read(f'{NAME}/Finish.lua') == Path(f'addon/{NAME}/Finish.lua').read_bytes()
    assert archive.read(toc) == Path('addon', toc).read_bytes()
    lua = archive.read(f'{NAME}/Guides.lua').decode()
    guides = re.findall(r'RXPGuides\.RegisterGuide\(\[\[\n(.*?)\n\]\]\)', lua, re.S)
    assert len(guides) == len(chapters)
    for guide, chapter in zip(guides, chapters):
        header, *steps = guide.split('\nstep\n')
        assert {'#forever', '<< Alliance Warrior', f'#group {GROUP}',
                '#name ' + chapter['name']} <= set(header.splitlines())
        branch = chapter.get('party')
        if branch:
            assert next(c for c in chapters if c['id'] == branch)['next'] == chapter['next']
        targets = [names[chapter[k]] for k in ('next', 'party') if k in chapter]
        links = re.findall(r'\.clicknext .*?\\(.*?) >> (.*?)\n', guide)
        assert [name for name, text in links if text.startswith('Continue')] == targets
        assert all(name == names[chapter['next']] for name, text in links if text.startswith('Leave'))
        assert steps.pop().startswith('    #label finished')
        if targets:
            steps.pop()
        assert len(steps) == len(chapter['steps'])
        for block, step in zip(steps, chapter['steps']):
            assert step['id'] not in seen
            seen.add(step['id'])
            assert block.startswith('    #label ' + step['id'] + '\n')
            assert '.xp 60,1,finished' in block
            if 'at' in step:
                zone, x, y = route['places'][step['at']]
                assert 0 < x < 100 and 0 < y < 100
                assert f'.goto {zone},{x},{y}\n' in block + '\n'
            if action := step.get('action'):
                verb, *args = action
                tag = '.' + verb + ' ' + ','.join(map(str, args))
                assert tag in [line.strip().split(' >>')[0] for line in block.splitlines()]
                if verb != 'xp':
                    assert str(args[0]) in route['quests']
    for band in route['bands']:
        c = next(c for c in chapters if c['level'] == band['level'])
        while c['steps'][-1].get('action') != ['xp', band['end']]:
            c = next(other for other in chapters if other['id'] == c['next'])
            assert c['level'] == band['level']
