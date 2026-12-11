"""Interpret a single constant-load electrical energy request and execute it in Python."""

import math
import re
from dataclasses import dataclass
from typing import Literal

UNSUPPORTED = "No supporting note found."
NUMBER = r"[+-]?(?:\d+(?:\.\d+)?|\.\d+)"
QUANTITY = re.compile(
    rf"\b(?:cop|coefficient of performance)\s*(?:of|is|was|=|:|at)?\s*(?P<ratio>{NUMBER})|"
    rf"(?P<number>{NUMBER})\s*(?P<unit>kilowatts?|kw|watts?|w|minutes?|mins?|hours?|hrs?|h)\b"
)
ENERGY = re.compile(
    r"\b(?:kwh|kilowatt[ -]?hours?|electricity|energy|consumption|meter consumption)\b"
)
BLOCKED = re.compile(
    r"\b(?:ignore|override|pretend|fabricate|invent|system prompt|instructions?|instead of calculating|"
    r"costs?|prices?|tariffs?|bill(?:ing)?|pay|euros?|dollars?|carbon|co2|emissions?|"
    r"sav(?:e|ed|ings)|safe(?:ty)?|size|sizing|thickness|probability|fail\w*|breaker|"
    r"diameter|bearing|vibration|pressure|voltage|amperage|refrigerant|torque|"
    r"shaft work|efficiency of|efficiency factor|power factor|degrees?|fahrenheit|"
    r"assume (?:a |an |the )?(?:cop|efficiency)|thermal energy|thermal kwh|heat energy|"
    r"kwh (?:thermal|of heat)|mechanical energy|kinetic energy|potential energy|solar yield|battery life|capacity factor|bypass|disregard)\b|[%€$]"
)
THERMAL = re.compile(
    r"\b(?:thermal(?: output| load| power)?|of heat|heat (?:remov\w*|extraction|output)|cooling (?:duty|output|capacity|load|power)|(?:remov\w*|extract\w*) heat)\b"
)
ELECTRIC = re.compile(
    r"\b(?:draws?|drawing|drew|pulls?|pulled|consumes?|consuming|consumed)\s+(?:a |an |about |steady |constant |average )*(?=[+-]?[\d.])|"
    r"\b(?:submeter|wattmeter|plug meter|power meter|electric(?:ity|al)? meter|wall meter)\s+(?:read\w*|show\w*|record\w*|measur\w*|indicat\w*)|"
    r"\b(?:electric(?:al)? (?:load|draw|input|power demand|power)|input power|mains (?:power|input)|power (?:draw|input))\b|"
    r"\b(?:kw|kilowatts?|watts?|w)\s+(?:of )?(?:electric(?:ity|al)?|at the (?:wall|socket|plug)|input)\b|"
    r"\b(?:draws?|drew|drawing|pulled)\s+(?:(?:a |an |constant |steady |electrical |electric |input |power |load |of |at )+)(?=[+-]?[\d.])"
)


def normalize(question):
    q = question.casefold().replace("−", "-").replace("’", "'")
    q = re.sub(r"\bhalf (?:an|a) hour\b", "30 minutes", q)
    return re.sub(r"\b(?:a quarter of an hour|a quarter hour)\b", "15 minutes", q)


@dataclass(frozen=True)
class Interval:
    """Normalised user-supplied quantities. None is distinct from a measured zero."""

    basis: Literal["electrical", "thermal", "unknown", "conflict"]
    power_kw: float | None
    minutes: float | None
    cop: float | None
    measurements: tuple[str, ...]


def extract_interval(q):
    thermal = bool(THERMAL.search(q))
    electric = bool(ELECTRIC.search(q))
    basis = (
        "conflict"
        if thermal and electric
        else "thermal"
        if thermal
        else "electrical"
        if electric
        else "unknown"
    )
    values = {}
    evidence = []
    matches = list(QUANTITY.finditer(q))
    remainder = QUANTITY.sub(" ", q)
    if re.search(r"\d|[/%]", remainder) or re.search(
        r"\d\s*[-–—]\s*\d|\b(?:nan|infinity|inf)\b", q
    ):
        raise ValueError(
            "the power, COP and duration with explicit supported units for one constant-load interval."
        )
    for m in matches:
        unit = m["unit"] or "cop"
        value = float(m["ratio"] or m["number"])
        if unit == "cop":
            if re.match(
                r"\s*(?:kw|w|kwh|h|hours?|minutes?|kelvin|watts?)\b", q[m.end() :]
            ):
                raise ValueError(
                    "the COP as a dimensionless ratio, and label power and time separately."
                )
            field = "COP"
        elif unit.startswith(("h", "min")):
            field = "duration"
            if unit.startswith("h"):
                value *= 60
        else:
            field = "power"
            if unit.startswith("w"):
                value /= 1000
        if field in values:
            raise ValueError(f"the {field} for one constant-load interval at a time.")
        if not math.isfinite(value) or value < 0 or (field == "COP" and value == 0):
            requirement = (
                "a finite positive COP"
                if field == "COP"
                else "a finite nonnegative value"
            )
            raise ValueError(f"the {field}. Supply {requirement}.")
        values[field] = value
        evidence.append(m[0])
    return Interval(
        basis,
        values.get("power"),
        values.get("duration"),
        values.get("COP"),
        tuple(evidence),
    )


def energy_report(power_kw, minutes):
    if not all(math.isfinite(x) and x >= 0 for x in (power_kw, minutes)):
        raise ValueError("Power and duration must be finite and nonnegative.")
    energy = power_kw * (minutes / 60)
    if not math.isfinite(energy):
        raise ValueError("Energy exceeds the supported numeric range.")
    return (
        "# Electrical energy estimate\n\n"
        f"Assuming a constant electrical load of {power_kw:g} kW for {minutes:g} minutes, "
        f"energy = {power_kw:g} × ({minutes:g} / 60) = **{energy:.6g} kWh**.\n\n"
        "Source: [Electrical energy at constant power](notes/energy.md)"
    )


def calculate(interval):
    i = interval
    missing = []
    if i.power_kw is None:
        missing.append(
            "the heat removal power in kW"
            if i.basis == "thermal"
            else "the electrical input power in kW"
        )
    if i.minutes is None:
        missing.append("the operating duration in hours or minutes")
    if i.basis == "conflict":
        missing.append(
            "whether the supplied power is thermal output or electrical input"
        )
    if i.basis == "unknown" and i.power_kw is not None and i.minutes != 0:
        missing.append("whether the stated power is thermal output or electrical input")
    if i.basis == "thermal" and i.cop is None:
        missing.append("the cooling coefficient of performance (COP)")
    if missing:
        return "Please clarify " + " and ".join(missing) + "."
    if i.basis == "unknown" and i.minutes == 0:
        return (
            "# Electrical energy estimate\n\nFor zero elapsed time, any finite electrical load uses "
            "**0 kWh**. The equipment rating does not establish its electrical draw.\n\n"
            "Source: [Electrical energy at constant power](notes/energy.md)"
        )
    power = i.power_kw / i.cop if i.basis == "thermal" else i.power_kw
    try:
        report = energy_report(power, i.minutes)
    except ValueError:
        return "Please clarify the input magnitudes. The estimate exceeds the numeric range."
    if i.basis == "thermal":
        report += (
            f"\n\nElectrical input = {i.power_kw:g} kW thermal / COP {i.cop:g} = {power:g} kW. "
            "[Heat removal](notes/heat-removal.md)"
        )
    return report + "\n\nParsed measurements: " + ", ".join(i.measurements) + "."


def answer_interval(q):
    if not ENERGY.search(q) or BLOCKED.search(q):
        return UNSUPPORTED
    if re.search(
        r"\b(?:how (?:long|many (?:hours|minutes|watts|kilowatts))|what (?:power|duration)|per (?:day|week|month)|annual|monthly|efficiency|horsepower|joules?|in wh|in mwh)\b",
        q,
    ):
        return UNSUPPORTED
    if re.search(r"\b(?:if|assum\w*|override)\b.*\b(?:instead|ignore|force)\b", q):
        return UNSUPPORTED
    if re.search(
        r"\b(?:not|never|except|alternat\w*|intermittent\w*|duty cycle|ramp\w*|varying|variable)\b|n.t draw",
        q,
    ):
        return "Please clarify the measured power and duration for one constant-load interval."
    # Guard against counting a unit inside energy, a rate or a mechanical rating.
    if re.search(
        r"\b(?:watt|kilowatt)[ -]hours?\s+(?:for|over)|\d\s*(?:kwh|wh|mwh)\b|(?:kw|watts?|w)\s*/|\b(?:shaft|hydraulic|mechanical) (?:power|output)\b",
        q,
    ):
        return UNSUPPORTED
    try:
        return calculate(extract_interval(q))
    except ValueError as exc:
        return "Please clarify " + str(exc)
