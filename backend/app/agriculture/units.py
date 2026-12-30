"""Indian agricultural unit conversion utilities."""

from __future__ import annotations

AREA_TO_SQM = {
    "sq_m": 1.0,
    "sqm": 1.0,
    "acre": 4046.8564224,
    "acres": 4046.8564224,
    "hectare": 10000.0,
    "ha": 10000.0,
    "gunta": 101.17141056,  # 1 acre = 40 guntas (Telangana, Andhra, Karnataka, Maharashtra)
    "guntas": 101.17141056,
    "cent": 40.468564224,  # 1 acre = 100 cents
}

MASS_TO_KG = {
    "g": 0.001,
    "kg": 1.0,
    "kilogram": 1.0,
    "quintal": 100.0,
    "q": 100.0,
    "tonne": 1000.0,
    "ton": 1000.0,
    "mt": 1000.0,
}

VOLUME_TO_LITRE = {
    "ml": 0.001,
    "l": 1.0,
    "litre": 1.0,
    "liter": 1.0,
    "kl": 1000.0,
}


def convert_area(value: float, from_unit: str, to_unit: str) -> float:
    f = from_unit.strip().lower()
    t = to_unit.strip().lower()
    if f not in AREA_TO_SQM or t not in AREA_TO_SQM:
        raise ValueError(f"Unsupported area unit: {from_unit} -> {to_unit}")
    sqm = float(value) * AREA_TO_SQM[f]
    return round(sqm / AREA_TO_SQM[t], 4)


def convert_mass(value: float, from_unit: str, to_unit: str) -> float:
    f = from_unit.strip().lower()
    t = to_unit.strip().lower()
    if f not in MASS_TO_KG or t not in MASS_TO_KG:
        raise ValueError(f"Unsupported mass unit: {from_unit} -> {to_unit}")
    kg = float(value) * MASS_TO_KG[f]
    return round(kg / MASS_TO_KG[t], 4)


def convert_volume(value: float, from_unit: str, to_unit: str) -> float:
    f = from_unit.strip().lower()
    t = to_unit.strip().lower()
    if f not in VOLUME_TO_LITRE or t not in VOLUME_TO_LITRE:
        raise ValueError(f"Unsupported volume unit: {from_unit} -> {to_unit}")
    litres = float(value) * VOLUME_TO_LITRE[f]
    return round(litres / VOLUME_TO_LITRE[t], 4)


def to_acres(value: float, unit: str = "acre") -> float:
    return convert_area(value, unit, "acre")


def format_inr(amount: float) -> str:
    """Format a number in Indian numbering style (e.g., ₹1,25,000.00)."""
    neg = amount < 0
    val = abs(float(amount))
    whole, dec = f"{val:.2f}".split(".")
    if len(whole) > 3:
        last3 = whole[-3:]
        rest = whole[:-3]
        groups = []
        while len(rest) > 2:
            groups.insert(0, rest[-2:])
            rest = rest[:-2]
        if rest:
            groups.insert(0, rest)
        formatted = ",".join(groups) + "," + last3
    else:
        formatted = whole
    sign = "-" if neg else ""
    return f"{sign}₹{formatted}.{dec}"
