import itertools
import random
import unittest
from batch_fit import plan


class BatchFit(unittest.TestCase):
    def test_example(self):
        result = plan([[500,100],[500,100],[300,100],[300,100]], pool=1000, slots=2, padding=0, block=1)
        self.assertEqual([b['indices'] for b in result['batches']], [[0,2],[1,3]])
        self.assertEqual(result['count'], 2)

    def test_alignment_boundary(self):
        self.assertEqual(plan([[128,96]], pool=256, slots=2)['reservations'], [256])
        with self.assertRaisesRegex(ValueError, '512'):
            plan([[129,96]], pool=256, slots=2)

    def test_slots_and_ties(self):
        jobs = [[9,1]] * 12
        result = plan(jobs, pool=99999, slots=5)
        self.assertEqual([len(b['indices']) for b in result['batches']], [5,5,2])
        self.assertEqual(result['batches'][0]['indices'], list(range(5)))
        self.assertEqual(plan(jobs,pool=99999,slots=1)['count'], 12)

    def test_bad_jobs(self):
        for jobs in [None, [], [[9,1]]*13, [[1]], [[True,1]], [[1,-1]], [0], [[42,2.5]]]:
            with self.assertRaises(ValueError):
                plan(jobs,pool=1000,slots=1)

    def test_smallest_count_against_all_permutations(self):
        rng = random.Random(7)
        for _ in range(40):
            sizes = [rng.randint(2,10) for _ in range(6)]
            slots = rng.randint(1,4)
            def consecutive(order):
                batches, total, width = 1, 0, 0
                for n in order:
                    if total+n > 10 or width == slots:
                        batches, total, width = batches+1, 0, 0
                    total += n
                    width += 1
                return batches
            expected = min(map(consecutive, itertools.permutations(sizes)))
            result = plan([[n-1,1] for n in sizes],pool=10,slots=slots,padding=0,block=1)
            self.assertEqual(result['count'],expected)
            self.assertEqual(sorted(i for b in result['batches'] for i in b['indices']),list(range(6)))
            for b in result['batches']:
                self.assertGreaterEqual(b['free'],0)
                self.assertLessEqual(len(b['indices']),slots)
