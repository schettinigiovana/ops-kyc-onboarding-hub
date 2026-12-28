"""CNPJ utilities: formatting, check-digit validation and generation of valid test numbers."""
import random
import re

W1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
W2 = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]


def only_digits(value: str) -> str:
    return re.sub(r"\D", "", str(value))


def _check_digit(digits: str, weights: list) -> str:
    total = sum(int(d) * w for d, w in zip(digits, weights))
    remainder = total % 11
    return "0" if remainder < 2 else str(11 - remainder)


def is_valid(cnpj: str) -> bool:
    """Return True when the CNPJ has 14 digits, is not a repeated sequence and both check digits match."""
    digits = only_digits(cnpj)
    if len(digits) != 14 or digits == digits[0] * 14:
        return False
    first = _check_digit(digits[:12], W1)
    second = _check_digit(digits[:12] + first, W2)
    return digits[-2:] == first + second


def format_cnpj(cnpj: str) -> str:
    d = only_digits(cnpj)
    return f"{d[:2]}.{d[2:5]}.{d[5:8]}/{d[8:12]}-{d[12:]}" if len(d) == 14 else cnpj


def generate(rng: random.Random) -> str:
    """Generate a valid, fictitious CNPJ (head office branch 0001) for test data."""
    base = "".join(str(rng.randint(0, 9)) for _ in range(8)) + "0001"
    first = _check_digit(base, W1)
    second = _check_digit(base + first, W2)
    return format_cnpj(base + first + second)
