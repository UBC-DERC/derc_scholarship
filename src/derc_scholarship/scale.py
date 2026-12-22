import math

from .initialize import Transform  # was: from .init_config import Transform


def scale(count: int, transform: Transform) -> float:
    match transform:
        case Transform.none:
            return float(count)
        case Transform.sqrt:
            return math.sqrt(count)
        case Transform.log10:
            return math.log10(count + 1)  # +1 keeps count=1 safe
        case _:
            return float(count)
