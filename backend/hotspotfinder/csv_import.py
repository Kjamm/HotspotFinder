"""Map delimited external alanine scan results to original PDB residues."""
import csv
import hashlib
import io
import math
import re
from collections import defaultdict
from itertools import islice

from . import analytics, store
from .structure import AA


ALIASES = {
    'number': ('number', 'residue', 'residue_id', 'residue_number', 'resnum', 'res-number', 'resid', 'resno', 'residue_index', 'resseq', 'position', 'site', 'pdb_residue', '잔기', '잔기번호', '위치'),
    'value': ('value', 'score', 'mcsm-ppi2-prediction', 'ddg', 'ΔΔG', 'delta_delta_g', 'ddg_bind', 'binding_ddg', 'ddg_mean', 'mean_ddg', 'mean', 'Predicted ΔΔG Affinity (kcal/mol)', 'Predicted ΔΔG (kcal/mol)', 'Predicted Affinity Change (kcal/mol)', '점수', '평균', '결합변화량'),
    'chain': ('chain', 'chain_id', 'pdb_chain', '체인'),
    'icode': ('icode', 'insertion_code', 'inscode', '삽입코드'),
    'wt': ('wt', 'wild_type', 'resname', 'wildtype_residue', '야생형'),
    'engine': ('engine', 'tool', 'method', 'program', '도구', '엔진'),
    'unit': ('unit', 'units', '단위'),
}
SITE = re.compile(r'(?:(?P<chain>[^:\s]):)?(?P<wt>[A-Za-z]{1,3})?(?P<number>[+-]?\d+)(?P<icode>[A-Za-z]?)')


def datasets(analysis_id):
    return sorted(store.listing('score_csv:' + analysis_id), key=lambda item: item['name'])


def table(content):
    content = content.lstrip('\ufeff').strip('\r\n')
    first = content.split('\n', 1)[0]
    # Count parsed header fields, so a quoted delimiter inside a label is ignored.
    def width(delimiter):
        return len(next(csv.reader([first], delimiter=delimiter), []))
    delimiter = max((',', ';', '\t'), key=width)
    reader = csv.DictReader(io.StringIO(content, newline=''), delimiter=delimiter, strict=True)
    headers = [s.strip() for s in reader.fieldnames or []]
    if len(headers) < 2 or len(headers) != len(set(headers)):
        raise ValueError('서로 다른 이름의 잔기 열과 점수 열이 있는 CSV를 선택하세요.')
    reader.fieldnames = headers
    return reader


def normalized(label):
    return re.sub(r'[\s_\-]+', '', label).casefold()


def detect(headers):
    mapping = {}
    for field, aliases in ALIASES.items():
        matches = [h for h in headers if normalized(h) in {normalized(a) for a in aliases}]
        canonical = next((h for h in matches if h.casefold() == field), None)
        if canonical or len(matches) == 1:
            mapping[field] = canonical or matches[0]
    return mapping


def native_defaults(headers):
    if any(normalized(h) == 'mcsmppi2prediction' for h in headers):
        return {'engine': 'mcsm_ppi2', 'unit': 'kcal/mol'}
    return {}


def preview(content):
    try:
        reader = table(content)
        sample = []
        for row in islice(reader, 4):
            if None in row or None in row.values():
                raise ValueError(f'CSV {reader.line_num}행의 열 개수가 헤더와 다릅니다.')
            sample.append([row[h] for h in reader.fieldnames])
        return {'headers': reader.fieldnames, 'columns': detect(reader.fieldnames), 'sample': sample, **native_defaults(reader.fieldnames)}
    except csv.Error as exc:
        raise ValueError('CSV 따옴표와 구분 기호를 확인하세요.') from exc


def match_residue(row, sites, line):
    site = SITE.fullmatch(row['number'].strip())
    if not site:
        raise ValueError(f'CSV {line}행의 잔기 번호 또는 점수가 유효하지 않습니다.')
    matches = sites.get(int(site['number']), [])
    for field in ('chain', 'icode', 'wt'):
        constraints = []
        if site[field]:
            constraints.append(site[field])
        if field in row:
            constraints.append(row[field].strip())
        for value in constraints:
            if field == 'wt':
                value = AA.get(value.upper(), value.upper())
            matches = [r for r in matches if r[field].strip() == value]
    if len(matches) > 1:
        raise ValueError(f'CSV {line}행에 맞는 잔기가 여러 개입니다. 체인과 삽입 코드를 지정하세요.')
    if not matches:
        raise ValueError(f'CSV {line}행의 원본 체인·번호·삽입 코드·야생형이 분석 잔기와 일치하지 않습니다.')
    return matches[0]


def import_scores(analysis, name, content, columns=None, engine='', unit='', direction='auto'):
    sites = defaultdict(list)
    for residue in analysis['rows']:
        sites[residue['number']].append(residue)
    outside_sites = defaultdict(list)
    scan_keys = {r['key'] for r in analysis['rows']}
    scan_chains = {r['chain'].strip() for r in analysis['rows']}
    for residue in analysis.get('mapping', []):
        if residue['key'] not in scan_keys:
            outside_sites[residue['number']].append(residue)
    skipped = 0
    groups = {}
    source_tools = set()
    try:
        reader = table(content)
        defaults = native_defaults(reader.fieldnames)
        mapping = detect(reader.fieldnames) if columns is None else columns
        if (not {'number', 'value'} <= mapping.keys() or not mapping.keys() <= ALIASES.keys()
                or not set(mapping.values()) <= set(reader.fieldnames)
                or len(mapping) != len(set(mapping.values()))):
            raise ValueError('CSV에서 잔기와 점수에 해당하는 서로 다른 열을 선택하세요.')
        for raw in reader:
            line = reader.line_num
            if None in raw or None in raw.values():
                raise ValueError(f'CSV {line}행의 열 개수가 헤더와 다릅니다.')
            row = {field: raw[h] for field, h in mapping.items()}
            if not row['value'].strip():
                continue
            meta = {k.casefold(): v.strip() for k, v in raw.items()}
            if meta.get('status') and any(s.strip().casefold() not in ('succeeded', 'success', 'complete', 'completed', 'done', '완료')
                                          for s in meta['status'].split('/')):
                continue
            if 'completed' in meta and 'planned' in meta and meta['completed'] != meta['planned']:
                continue
            try:
                score = float(row['value'])
                if not math.isfinite(score):
                    raise ValueError()
            except ValueError:
                raise ValueError(f'CSV {line}행의 잔기 번호 또는 점수가 유효하지 않습니다.') from None
            if meta.get('mutant', 'A').upper() not in ('A', 'ALA'):
                raise ValueError(f'CSV {line}행은 알라닌 치환 결과여야 합니다.')
            site = SITE.fullmatch(row['number'].strip())
            chain = row.get('chain', '').strip() or (site['chain'] if site else None)
            if chain is not None and chain not in scan_chains:
                match_residue(row, outside_sites, line)
                skipped += 1
                continue
            residue = match_residue(row, sites, line)
            source_tool = row.get('engine', '').strip()
            if source_tool and engine:
                source_tools.add(source_tool.casefold())
                if len(source_tools) > 1:
                    raise ValueError('여러 도구가 포함된 파일입니다. 계산 도구에서 CSV의 도구 열 사용을 선택하세요.')
            tool = engine.strip() or source_tool or defaults.get('engine', '')
            # Preserve supplied units. An entered unit is a fallback, never a conversion.
            score_unit = row.get('unit', '').strip() or unit.strip()
            if not score_unit and analytics.result_engine(tool) == defaults.get('engine'):
                score_unit = defaults.get('unit', '')
            if not tool or not score_unit or max(len(tool), len(score_unit)) > 80:
                raise ValueError(f'CSV {line}행의 엔진 이름과 단위를 확인하세요.')
            series = groups.setdefault(tool, {'engine': tool, 'unit': score_unit, 'values': {}})
            if series['unit'] != score_unit or residue['key'] in series['values']:
                raise ValueError(f'CSV {line}행에 같은 엔진의 잔기가 중복되거나 단위가 섞여 있습니다.')
            applied = direction
            if applied == 'auto':
                applied = meta.get('score_direction') or (
                    'strengthening_positive' if analytics.result_engine(tool) == 'mcsm_ppi2' else 'weakening_positive')
            if applied not in ('strengthening_positive', 'weakening_positive'):
                raise ValueError('입력 점수의 부호 방향을 확인하세요.')
            series['values'][residue['key']] = -score if applied == 'strengthening_positive' else score
    except csv.Error as exc:
        raise ValueError('CSV 따옴표와 구분 기호를 확인하세요.') from exc
    if not groups:
        raise ValueError('CSV에 불러올 완료 점수가 없습니다.')
    dataset = {'name': name, 'sha256': hashlib.sha256(content.encode()).hexdigest(),
               'series': list(groups.values()), 'skipped_count': skipped}
    store.save('score_csv:' + analysis['id'], name, dataset, analysis_id=analysis['id'])
    return dataset
