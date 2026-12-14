"""Validate public sources and data with only the Python standard library."""
import ast
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]
project = root / 'Project' / 'ShanCheng'
survey = root / 'GeoData' / 'HYC'


def load(path):
    return json.loads(path.read_bytes())


def check():
    descriptor = load(project / 'ShanCheng.uproject')
    modules = [module['Name'] for module in descriptor['Modules']]
    assert set(modules) == {'ShanCheng', 'ShanChengEditor'}
    for module in modules:
        assert (project / 'Source' / module / (module + '.Build.cs')).is_file()
    play = load(project / 'Content' / 'SCData' / 'Hongyadong.json')['play']
    assert len(play['jobs']) == 8
    assert len(play['lifts']) == 7
    assert len(play['midnight']) >= 33
    assert 'home' in play and len(play['ui']['glyphs']) > 800
    count = 0
    for layer in survey.glob('*.geojson'):
        data = load(layer)
        assert data['type'] == 'FeatureCollection' and 'ODbL' in data['license']
        assert all(f['geometry']['coordinates'] for f in data['features'])
        count += len(data['features'])
    assert count == 4483
    files = list((root / 'Tools').rglob('*.py'))
    for src in files:
        ast.parse(src.read_text(encoding='utf-8-sig'), filename=str(src))
    print(f'Checked {len(modules)} Unreal modules, {len(play["jobs"])} jobs, '
          f'{count:,} mapped features and {len(files)} Python source files.')


if __name__ == '__main__':
    check()
