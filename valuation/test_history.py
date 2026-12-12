import unittest
from io import StringIO
from datetime import date
from history import ingest, search, comparable_range

NOW = date(2026, 1, 1)
GRANTS = {'synthetic': {'active': True, 'purposes': ['auction_analysis'], 'expires': date(2027, 1, 1)}}
HEADER = 'sale_id,registration,sale_date,hammer_pence\n'
ROWS = ''.join(f'{i},ZZ {i},2025-01-01,{i*10000}\n' for i in range(1, 7))

def load(rows=ROWS, grants=GRANTS):
    return ingest(StringIO(HEADER+rows), 'synthetic', grants, NOW)

class HistoryTests(unittest.TestCase):
    def test_permission(self):
        with self.assertRaises(PermissionError): load(grants={})
    def test_expiry(self):
        with self.assertRaises(PermissionError): load(grants={'synthetic': dict(GRANTS['synthetic'], expires=NOW)})
    def test_dedup(self):
        self.assertEqual(len(load(ROWS+ROWS)), 6)
    def test_repeat_sale(self):
        self.assertEqual(len(search(load(ROWS+'7,ZZ1,2025-02-01,20000\n'), 'zz 1', NOW)), 2)
    def test_conflict(self):
        with self.assertRaises(ValueError): load(ROWS+'1,ZZ1,2025-02-01,20000\n')
    def test_future(self):
        with self.assertRaises(ValueError): load('1,ZZ1,2027-01-01,100\n')
    def test_range(self):
        result = comparable_range(load(), 'ZZ9', NOW)
        self.assertEqual((result['low_pence'], result['high_pence']), (10000, 60000))
    def test_abstain(self):
        self.assertEqual(comparable_range(load(), 'ZZ99', NOW)['status'], 'insufficient_evidence')
    def test_cutoff(self):
        self.assertEqual(search(load(), 'ZZ1', date(2025,1,1)), [])
    def test_invalid_price(self):
        with self.assertRaises(ValueError): load('1,ZZ1,2025-01-01,-1\n')

if __name__ == '__main__': unittest.main()
