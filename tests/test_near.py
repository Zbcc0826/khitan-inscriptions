import sys
import unittest
from pathlib import Path
from itertools import product

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from atlas_near import near,flatten
sys.path.pop(0)


class NearSearch(unittest.TestCase):
    def test_against_direct_extension(self):
        rows=[dict(doc=d,line='1',slot='1',num=s) for d,s in
              [('a','001-002-003-004-005-006-007-008-009-010-011-012'),
               ('b','001-002-003-004-005-006.1-007-008-009-010-011-012'),
               ('c','003-002-003-004-005-006-□-008-009-010-011-011')]]
        docs=flatten(rows)
        ref=set()
        for d,e in product(docs,repeat=2):
            if d>=e:
                continue
            a,b=([x[0] for x in docs[t]] for t in (d,e))
            for i,j in product(range(len(a)),range(len(b))):
                if not a[i] or not b[j] or a[i]==b[j]:
                    continue
                l=r=0
                while l<min(i,j) and a[i-l-1] and a[i-l-1]==b[j-l-1]:
                    l+=1
                while i+r+1<len(a) and j+r+1<len(b) and a[i+r+1] and a[i+r+1]==b[j+r+1]:
                    r+=1
                if l+r>=5:
                    ref.add((d,i,e,j,l,r))
        self.assertIn(('a',5,'b',5,5,6),ref)
        self.assertCountEqual(near(docs),ref)
