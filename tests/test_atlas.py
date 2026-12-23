import csv
import unittest
from pathlib import Path
from collections import Counter,defaultdict

folder=Path(__file__).resolve().parents[1]/'docs/atlas'
def load(name):
    with (folder/name).open(encoding='utf-8-sig') as f:
        return list(csv.reader(f))[1:]

class Atlas(unittest.TestCase):
    def test_addresses(self):
        cells=defaultdict(list)
        for r in load('positions.csv'):
            cells[tuple(r[:2])].append(int(r[2]))
            self.assertTrue(0<=int(r[7])<=8)
        self.assertEqual(len(cells),711)
        self.assertEqual(sum(map(len,cells.values())),22664)
        rows=load('lines.csv')
        self.assertEqual(Counter(x[2]for x in rows),{'史传对读':8,'片段研判':36,'词组索引':562,'待释':105})
        for r in rows:
            self.assertEqual(cells.pop(tuple(r[:2])),list(range(1,int(r[8])+1)))
        self.assertFalse(cells)
        self.assertEqual(len(load('index.csv')),26)

    def test_public(self):
        html=(folder/'reader.html').read_text()
        self.assertNotIn('/*ATLAS*/',html)
        self.assertNotIn('iVBORw0KGgoAAA',html)
        self.assertNotIn('/Users/',html)
        self.assertIn("default-src 'none'",html)
        self.assertIn('JU.21',html)
