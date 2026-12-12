"""Synthetic-only auction baseline; no live data or network."""
import csv
import re
from datetime import date
from statistics import median


def normalize(mark):
    if not isinstance(mark, str) or not re.fullmatch(r'[A-Za-z0-9 ]{2,12}', mark):
        raise ValueError('invalid mark')
    value = mark.replace(' ', '').upper()
    if not 2 <= len(value) <= 8 or not re.search('[A-Z]', value) or not re.search('[0-9]', value):
        raise ValueError('invalid mark')
    return value


def ingest(stream, source, grants, as_of):
    # Registry must be trusted, never supplied by the CSV uploader.
    grant = grants.get(source, {})
    if source != 'synthetic' or grant.get('active') is not True or 'auction_analysis' not in grant.get('purposes', ()) or grant.get('expires', date.min) <= as_of:
        raise PermissionError('source not permitted')
    rows = {}
    reader = csv.DictReader(stream)
    if reader.fieldnames != ['sale_id', 'registration', 'sale_date', 'hammer_pence']:
        raise ValueError('unexpected schema')
    for row in reader:
        if None in row or any(v is None for v in row.values()):
            raise ValueError('malformed row')
        mark = normalize(row['registration'])
        sold = date.fromisoformat(row['sale_date'])
        price = int(row['hammer_pence'])
        if not row['sale_id'].strip() or sold > as_of or price <= 0:
            raise ValueError('invalid sale')
        record = (source, row['sale_id'], mark, sold, price, row['registration'])
        key = (source, row['sale_id'])
        if key in rows and rows[key] != record:
            raise ValueError('conflicting sale ID')
        rows[key] = record
    return tuple(rows.values())


def search(records, mark, as_of):
    mark = normalize(mark)
    return sorted((r for r in records if r[2] == mark and r[3] < as_of), key=lambda r: r[3], reverse=True)


def comparable_range(records, mark, as_of):
    mark = normalize(mark)
    pattern = lambda s: re.sub('[A-Z]', 'L', re.sub('[0-9]', 'D', s))
    candidates = [r for r in records if r[3] < as_of and pattern(r[2]) == pattern(mark)]
    candidates.sort(key=lambda r: (-sum(a == b for a, b in zip(mark, r[2])), -r[3].toordinal(), r[1]))
    chosen = []
    seen = set()
    for r in candidates:
        if r[2] not in seen:
            chosen.append(r)
            seen.add(r[2])
        if len(chosen) == 10:
            break
    if len(chosen) < 5:
        return {'status': 'insufficient_evidence', 'count': len(chosen)}
    prices = [r[4] for r in chosen]
    return {'status': 'synthetic_auction_only', 'low_pence': min(prices), 'high_pence': max(prices), 'median_pence': median(prices), 'comparables': chosen}
