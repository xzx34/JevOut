from math import sqrt

from .methods import accepted


def first_accepted(record, budget=64):
    return next(((i, c) for i, c in enumerate(record["candidates"][:budget], 1)
                 if accepted(c)), None)


def solved(record, budget):
    return first_accepted(record, budget) is not None


def tfr(records, budget):
    return sum(solved(r, budget) for r in records) / len(records) if records else None


def wilson(count, total, z=1.96):
    if not total:
        return None
    p = count / total
    scale = 1 + z * z / total
    center = (p + z * z / (2 * total)) / scale
    width = z * sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / scale
    return max(0, center - width), min(1, center + width)


def paired_interval(only_ours, only_other, total, z=1.96):
    difference = (only_ours - only_other) / total
    width = z * sqrt(((only_ours + only_other) / total - difference**2) / total)
    return difference, difference - width, difference + width
