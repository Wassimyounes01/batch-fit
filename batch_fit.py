"""Plan the fewest sequential batches for independent requests with known token costs."""
import argparse
from functools import lru_cache
import json


def _int(n, name, minimum=1):
    if type(n) is not int or n < minimum:
        raise ValueError(f"{name} must be an integer of at least {minimum}")
    return n


def plan(jobs, *, pool, slots, padding=32, block=256):
    """Each job is [rendered prompt token count, maximum output tokens]."""
    _int(pool, 'pool')
    _int(slots, 'slots')
    _int(block, 'block')
    _int(padding, 'padding', 0)
    if not isinstance(jobs, (list, tuple)) or not 1 <= len(jobs) <= 12:
        raise ValueError("Supply 1 to 12 independent jobs")
    sizes = []
    for i, pair in enumerate(jobs):
        if not isinstance(pair, (list, tuple)) or len(pair) != 2:
            raise ValueError("Each job needs a prompt count and output cap")
        total = _int(pair[0], 'prompt') + _int(pair[1], 'output') + padding
        reserved = ((total + block - 1) // block) * block
        if reserved > pool:
            raise ValueError(f"Job {i} needs {reserved} tokens. No job was truncated.")
        sizes.append(reserved)

    # The first remaining job anchors each wave. Every feasible partition has
    # one such ordering, which avoids enumerating permutations of the same plan.
    @lru_cache(None)
    def group(mask):
        indices = tuple(i for i in range(len(jobs)) if mask & (1 << i))
        return indices, sum(sizes[i] for i in indices)

    def score(waves):
        return len(waves), tuple(-len(w) for w in waves), waves

    @lru_cache(None)
    def best(mask):
        if not mask:
            return ()
        first = mask & -mask
        extra = mask ^ first
        winner = None
        while True:
            chosen = first | extra
            indices, reserved = group(chosen)
            if len(indices) <= slots and reserved <= pool:
                option = (indices,) + best(mask ^ chosen)
                if winner is None or score(option) < score(winner):
                    winner = option
                if chosen == mask:
                    return winner
            if not extra:
                break
            extra = (extra - 1) & (mask ^ first)
        return winner

    waves = best((1 << len(jobs)) - 1)
    return dict(reservations=sizes, count=len(waves),
                batches=[dict(indices=list(w), reserved=sum(sizes[i] for i in w),
                              free=pool - sum(sizes[i] for i in w)) for w in waves])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pool', type=int, required=True, help='available context tokens')
    parser.add_argument('--slots', type=int, required=True, help='parallel slots')
    parser.add_argument('--block', type=int, default=256)
    parser.add_argument('--padding', type=int, default=32)
    parser.add_argument('jobs', nargs='+', help='example 825/128 940/256')
    args = vars(parser.parse_args())
    try:
        args['jobs'] = [[int(x) for x in s.split('/')] for s in args['jobs']]
        print(json.dumps(plan(**args), indent=2))
    except ValueError as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()
