"""Read, align and score reviewed SAR records without making model calls.

The three public functions operate on one patent at a time. Semantic decisions
come from independently reviewed source evidence; this module does not certify
the accuracy of a semantic Judge.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
import unicodedata
from dataclasses import dataclass
from decimal import Decimal, DecimalException, Underflow, localcontext
from functools import lru_cache
from types import MappingProxyType
from collections.abc import Mapping
from typing import Literal

import pint
from rdkit import Chem, rdBase
from scipy.optimize import linear_sum_assignment

__all__ = ["read_predictions", "match_records", "score_records"]

CONTENT_FIELDS = (
    "SubstanceCode",
    "Indicator",
    "Value",
    "Unit",
    "ExperimentalModel",
    "ExperimentalTarget",
    "ExperimentalMethod",
    "inchikey",
)
FIELDS = CONTENT_FIELDS + ("Activity_position", "Structure_position")
_NATIVE_FIELDS = (
    "substance_code",
    "indicator",
    "value",
    "unit",
    "experimental_subject",
    "experimental_target",
    "experimental_method",
)
_KEY = re.compile(r"[A-Z]{14}-[A-Z]{10}-[A-Z]")
_NUMBER = r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?"
_UNITS = pint.UnitRegistry(non_int_type=Decimal)
_UNITS.define("fold = []")
Status = Literal["correct", "incorrect", "unresolved", "not_applicable"]


@dataclass(frozen=True)
class Position:
    page: int | None
    box: tuple[float, ...] | None

    @property
    def complete(self) -> bool:
        return self.page is not None and self.box is not None

    @property
    def present(self) -> bool:
        return self.page is not None or self.box is not None


@dataclass(frozen=True)
class Structure:
    inchikey: str | None
    positions: tuple[Position, ...]
    attempted: bool = True
    error: str | None = None


@dataclass(frozen=True)
class Record:
    values: Mapping[str, str | None]
    structures: tuple[Structure, ...]
    activity_positions: tuple[Position, ...]
    _raw_json: str

    @property
    def raw(self) -> dict:
        return json.loads(self._raw_json)

    def present(self, field: str) -> bool:
        if field == "inchikey":
            return any(s.attempted for s in self.structures)
        if field == "Activity_position":
            return any(p.present for p in self.activity_positions)
        if field == "Structure_position":
            return any(p.present for s in self.structures for p in s.positions)
        return self.values[field] is not None


@dataclass(frozen=True)
class Alignment:
    prediction_count: int
    reference_count: int
    pairs: tuple[tuple[int, int], ...]
    unresolved: tuple[tuple[int, int], ...]
    fingerprint: str


@dataclass(frozen=True)
class Decision:
    status: Status
    reason: str

    def as_dict(self) -> dict:
        return {"status": self.status, "reason": self.reason}


def _exact_keys(value: object, keys: set[str], label: str) -> dict:
    if not isinstance(value, dict) or set(value) != keys:
        raise ValueError(f"{label} must contain exactly {sorted(keys)}")
    return value


def _unique_object(pairs: list[tuple[str, object]]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def _strict_json(text: str) -> object:
    def reject_constant(value: str):
        raise ValueError(f"Non-finite JSON number: {value}")

    return json.loads(
        text, object_pairs_hook=_unique_object, parse_constant=reject_constant
    )


def _canonical(value: object) -> str:
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    )


def _fingerprint(
    predictions: list[Record], references: list[dict], pairs, unresolved
) -> str:
    payload = [[p._raw_json for p in predictions], references, pairs, unresolved]
    return hashlib.sha256(_canonical(payload).encode()).hexdigest()


def _scalar(value: object, label: str) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} must be nonempty text or null")
    return value


def _position(value: object, page_count: int) -> Position:
    item = _exact_keys(value, {"pageIndex", "bbox"}, "Location")
    page, box = item["pageIndex"], item["bbox"]
    if page is not None and (type(page) is not int or not 0 <= page < page_count):
        raise ValueError("pageIndex must be a zero-based physical page in this PDF")
    if box is not None:
        if (
            not isinstance(box, list)
            or len(box) != 4
            or any(
                type(v) not in (int, float) or not math.isfinite(v) or not 0 <= v <= 1
                for v in box
            )
            or box[0] >= box[2]
            or box[1] >= box[3]
        ):
            raise ValueError("bbox must be normalized [x_min,y_min,x_max,y_max]")
        box = tuple(box)
    return Position(page, box)


def _positions(value: object, page_count: int) -> tuple[Position, ...]:
    if not isinstance(value, list):
        raise ValueError("Locations must be an array")
    return tuple(_position(p, page_count) for p in value)


def _chemical_key(smiles: str) -> str:
    parameters = Chem.SmilesParserParams()
    parameters.parseName = False
    parameters.allowCXSMILES = False
    with rdBase.BlockLogs():
        molecule = Chem.MolFromSmiles(smiles, parameters)
        if (
            molecule is None
            or molecule.GetNumAtoms() == 0
            or any(a.GetAtomicNum() <= 0 or a.HasQuery() for a in molecule.GetAtoms())
            or any(b.HasQuery() for b in molecule.GetBonds())
        ):
            raise ValueError("SMILES is not a complete finite molecular graph")
        key = Chem.MolToInchiKey(molecule)
    if not key:
        raise ValueError("SMILES cannot produce a Standard InChIKey")
    return key


def read_predictions(text: str, *, page_count: int) -> list[Record]:
    """Read the strict public JSON contract, retaining item-level chemical errors.

    JSON, type and coordinate errors reject the response. A chemically invalid
    SMILES or disagreement with its explicit key remains on that item; its
    seven activity fields and all other items are retained. Never deduplicate
    repeated measurements.
    """
    if type(page_count) is not int or page_count < 1:
        raise ValueError("page_count must be a positive integer")
    root = _exact_keys(_strict_json(text), {"items"}, "Response")
    if not isinstance(root["items"], list):
        raise ValueError("items must be an array")
    result = []
    expected = set(_NATIVE_FIELDS) | {"structure", "activity_location", "value_source"}
    for item in root["items"]:
        item = _exact_keys(item, expected, "Measurement")
        values = {
            field: _scalar(item[native], native)
            for field, native in zip(CONTENT_FIELDS[:7], _NATIVE_FIELDS)
        }
        _scalar(item["value_source"], "value_source")
        activity = _positions(item["activity_location"], page_count)
        structures = []
        if item["structure"] is not None:
            obj = _exact_keys(item["structure"], {"components"}, "structure")
            if not isinstance(obj["components"], list):
                raise ValueError("structure.components must be an array")
            for component in obj["components"]:
                component = _exact_keys(
                    component,
                    {"inchikey", "smiles", "pageIndex", "bbox"},
                    "Structure candidate",
                )
                key = _scalar(component["inchikey"], "inchikey")
                smiles = _scalar(component["smiles"], "smiles")
                if key is not None and _KEY.fullmatch(key) is None:
                    raise ValueError(
                        "inchikey must be a full Standard InChIKey or null"
                    )
                location = _position(
                    {k: component[k] for k in ("pageIndex", "bbox")}, page_count
                )
                error = None
                if smiles is not None:
                    try:
                        calculated = _chemical_key(smiles)
                        if key is not None and key != calculated:
                            raise ValueError("Explicit InChIKey disagrees with SMILES")
                        key = key or calculated
                    except ValueError as exc:
                        error = str(exc)
                structures.append(
                    Structure(
                        key, (location,), key is not None or smiles is not None, error
                    )
                )
        result.append(
            Record(
                MappingProxyType(values), tuple(structures), activity, _canonical(item)
            )
        )
    return result


def _reference_record(raw: dict, page_count: int) -> Record:
    values = {f: _scalar(raw.get(f), f) for f in CONTENT_FIELDS[:7]}
    structures = []
    for entity in raw.get("structures", []):
        key = _scalar(entity.get("inchikey"), "reference inchikey")
        if key is not None and _KEY.fullmatch(key) is None:
            raise ValueError("Malformed reference InChIKey")
        locations = []
        for occurrence in entity.get("occurrences", []):
            locations.append({k: occurrence[k] for k in ("pageIndex", "bbox")})
            for name in occurrence.get("names", []):
                locations.extend(name.get("positions") or [])
        structures.append(
            Structure(key, _positions(locations, page_count), key is not None)
        )
    return Record(
        MappingProxyType(values),
        tuple(structures),
        _positions(raw.get("Activity_position", []), page_count),
        _canonical(raw),
    )


def _index(value: object, size: int, label: str) -> int:
    if type(value) is not int or not 0 <= value < size:
        raise ValueError(f"{label} is outside the supplied record list")
    return value


def _review_decision(
    value: object, scope: dict[str, str], *, alignment=False
) -> Decision:
    item = _exact_keys(value, {"status", "reason", "evidence"}, "Review decision")
    allowed = {"correct", "incorrect", "unresolved", "not_applicable"}
    if (
        not isinstance(item["status"], str)
        or item["status"] not in allowed
        or alignment
        and item["status"] == "not_applicable"
    ):
        raise ValueError("Invalid review status")
    reason = _scalar(item["reason"], "review reason")
    if reason is None:
        raise ValueError("A review decision needs a reason")
    citations = item["evidence"]
    if not isinstance(citations, list):
        raise ValueError("Review evidence must be an array")
    if item["status"] in {"correct", "incorrect"} and not citations:
        raise ValueError("A determined semantic review requires source evidence")
    for citation in citations:
        citation = _exact_keys(citation, {"id", "quote"}, "Citation")
        quote = citation["quote"]
        if (
            not isinstance(citation["id"], str)
            or citation["id"] not in scope
            or not isinstance(scope[citation["id"]], str)
            or not isinstance(quote, str)
            or not quote.strip()
            or len(quote) > 800
            or quote not in scope[citation["id"]]
        ):
            raise ValueError(
                "Citation must be an exact quote within this measurement's evidence scope"
            )
    return Decision(item["status"], reason)


def match_records(
    predictions: list[Record],
    references: list[dict],
    alignment: dict,
    evidence: dict[str, dict[str, str]],
) -> Alignment:
    """Freeze a maximum-cardinality one-to-one assignment of reviewed true edges.

    Evidence scopes are 'prediction:reference', for example '0:2'. Unresolved
    edges never participate in assignment and always prevent final scoring.
    No confidence weight can trade away a confirmed match.
    """
    prediction_count, reference_count = len(predictions), len(references)
    root = _exact_keys(alignment, {"pairs"}, "Alignment review")
    if not isinstance(root["pairs"], list):
        raise ValueError("Alignment pairs must be an array")
    accepted, unresolved, seen = set(), [], set()
    for item in root["pairs"]:
        item = _exact_keys(
            item,
            {"prediction", "reference", "status", "reason", "evidence"},
            "Alignment pair",
        )
        pair = (
            _index(item["prediction"], prediction_count, "prediction"),
            _index(item["reference"], reference_count, "reference"),
        )
        if pair in seen:
            raise ValueError("Duplicate alignment pair")
        seen.add(pair)
        decision = _review_decision(
            {k: item[k] for k in ("status", "reason", "evidence")},
            evidence.get(f"{pair[0]}:{pair[1]}", {}),
            alignment=True,
        )
        if decision.status == "correct":
            accepted.add(pair)
        elif decision.status == "unresolved":
            unresolved.append(pair)
    pairs = []
    if prediction_count and reference_count:
        costs = [
            [-1 if (p, r) in accepted else 1 for r in range(reference_count)]
            + [0] * prediction_count
            for p in range(prediction_count)
        ]
        rows, columns = linear_sum_assignment(costs)
        pairs = [
            (int(p), int(r))
            for p, r in zip(rows, columns)
            if int(r) < reference_count and (int(p), int(r)) in accepted
        ]
    return Alignment(
        prediction_count,
        reference_count,
        tuple(pairs),
        tuple(unresolved),
        _fingerprint(predictions, references, pairs, unresolved),
    )


def _normalized(value: str) -> str:
    return " ".join(unicodedata.normalize("NFC", value).split())


def _measurement(value: str):
    source = _normalized(value).replace("−", "-").replace("≤", "<=").replace("≥", ">=")
    source = source.replace("+/-", "±")
    source = re.sub(
        r"^(approximately|approx\.?|about|约|大约)\s*", "~", source, flags=re.I
    )
    source = re.sub(r"\s+", "", source)
    for pattern, kind in [
        (rf"(?P<operator><=|>=|<|>|=|~|≈)?(?P<a>{_NUMBER})", "point"),
        (rf"(?P<a>{_NUMBER})±(?P<b>{_NUMBER})", "uncertainty"),
        (rf"(?P<a>{_NUMBER})(?:-|–|至)(?P<b>{_NUMBER})", "range"),
    ]:
        match = re.fullmatch(pattern, source)
        if match:
            try:
                values = tuple(
                    Decimal(match[x]) for x in ("a", "b") if x in match.groupdict()
                )
            except DecimalException:
                return None
            if kind == "uncertainty" and values[1] < 0:
                return None
            operator = match.groupdict().get("operator") or "="
            if operator == "≈":
                operator = "~"
            return kind, operator, values
    return None


@lru_cache(maxsize=1024)
def _unit(value: str):
    source = value.replace("²", "^2").replace("³", "^3")
    source = unicodedata.normalize("NFKC", source)
    source = _normalized(source).replace("μ", "u").replace("µ", "u")
    source = source.replace("·", "*").replace("×", "*").replace("／", "/")
    aliases = {
        "uM": "micromolar",
        "nM": "nanomolar",
        "pM": "picomolar",
        "mM": "millimolar",
        "倍": "fold",
        "无": "dimensionless",
    }
    try:
        return _UNITS.parse_units(aliases.get(source, source))
    except (pint.errors.PintError, ValueError, TypeError):
        return None


def _unit_role(unit) -> str:
    name = str(unit)
    if unit.dimensionality:
        return "dimensional"
    if "gram" in name:
        return "mass_ratio"
    if "percent" in name:
        return "percent"
    if "fold" in name:
        return "fold"
    return "unspecified"


def _value_unit(
    prediction: Record, reference: Record
) -> tuple[Decision | None, Decision | None]:
    pv, rv = prediction.values["Value"], reference.values["Value"]
    pu, ru = prediction.values["Unit"], reference.values["Unit"]
    if pv is None or rv is None or (pu is None) != (ru is None):
        return None, None
    same_units = pu is None or _normalized(pu).replace("μ", "u").replace(
        "µ", "u"
    ) == _normalized(ru).replace("μ", "u").replace("µ", "u")
    units = None
    if same_units:
        unit_result = (
            None if pu is None else Decision("correct", "Same unit representation")
        )
    else:
        left, right = _unit(pu), _unit(ru)
        if left is None or right is None:
            return None, None
        if left.dimensionality != right.dimensionality:
            wrong = Decision("incorrect", "Incompatible measurement dimensions")
            return wrong, wrong
        if not left.dimensionality and _unit_role(left) != _unit_role(right):
            return None, None
        units = left, right
        unit_result = Decision("correct", "Compatible dimensions and measurement roles")
    p, r = _measurement(pv), _measurement(rv)
    if p is None or r is None:
        if same_units and _normalized(pv) == _normalized(rv):
            return Decision("correct", "Same qualitative measurement"), unit_result
        return None, unit_result
    if p[:2] != r[:2]:
        return (
            Decision("incorrect", "Comparator, range or uncertainty differs"),
            unit_result,
        )
    if same_units:
        equal = p[2] == r[2]
    else:
        left, right = units

        def convert(value: Decimal) -> Decimal:
            result = _UNITS.Quantity(value, left).to(right).magnitude
            if not isinstance(result, Decimal) or not result.is_finite():
                raise ValueError("Numeric conversion is not finite Decimal arithmetic")
            return result

        try:
            with localcontext() as context:
                context.traps[Underflow] = True
                origin = convert(Decimal(0))
                scale = convert(Decimal(1)) - origin
                next_scale = convert(Decimal(2)) - convert(Decimal(1))
                tolerance = Decimal("1e-12")
                if (
                    abs(next_scale - scale)
                    > max(abs(scale), abs(next_scale)) * tolerance
                ):
                    return (
                        Decision(
                            "unresolved",
                            "Non-affine unit conversion requires verified review",
                        ),
                        unit_result,
                    )
                converted = [convert(v) for v in p[2]]
                if p[0] == "uncertainty":
                    converted[1] = p[2][1] * abs(scale)
                equal = all(
                    abs(a - b) <= max(abs(a), abs(b)) * tolerance
                    for a, b in zip(converted, r[2])
                )
        except (DecimalException, pint.errors.PintError, ValueError):
            return (
                Decision(
                    "unresolved", "Numeric conversion needs a verified representation"
                ),
                unit_result,
            )
    return (
        Decision(
            "correct" if equal else "incorrect",
            "Complete measurement compared with its unit",
        ),
        unit_result,
    )


def _iou(a: Position, b: Position) -> float | None:
    if a.page is not None and b.page is not None and a.page != b.page:
        return 0.0
    if not a.complete or not b.complete:
        return None
    x1, y1 = max(a.box[0], b.box[0]), max(a.box[1], b.box[1])
    x2, y2 = min(a.box[2], b.box[2]), min(a.box[3], b.box[3])
    intersection = max(0, x2 - x1) * max(0, y2 - y1)
    area = lambda box: (box[2] - box[0]) * (box[3] - box[1])
    return intersection / (area(a.box) + area(b.box) - intersection)


def _geometry(
    prediction: Record,
    reference: Record,
    field: str,
    identity: Decision | None = None,
    reviewed: Decision | None = None,
) -> Decision:
    if field == "Activity_position":
        left, right = prediction.activity_positions, reference.activity_positions
        pairs = [(a, b) for a in left for b in right]
    else:
        left = tuple(p for s in prediction.structures for p in s.positions)
        right = tuple(p for s in reference.structures for p in s.positions)
        pairs = [
            (a, b)
            for ps in prediction.structures
            for rs in reference.structures
            if ps.inchikey is not None and ps.inchikey == rs.inchikey
            for a in ps.positions
            for b in rs.positions
        ]
    if not any(p.present for p in left + right):
        return Decision("not_applicable", "Neither side supplies geometric evidence")
    if not any(p.complete for p in right):
        return (
            reviewed
            if reviewed is not None and reviewed.status == "incorrect"
            else Decision("unresolved", "No complete geometric reference")
        )
    if not any(p.complete for p in left):
        return Decision("incorrect", "Required predicted page or box is missing")
    if field == "Structure_position":
        reference_keys = {s.inchikey for s in reference.structures if s.inchikey}
        if any(
            s.attempted and s.inchikey not in reference_keys
            for s in prediction.structures
        ):
            if identity is not None and identity.status == "incorrect":
                return Decision(
                    "incorrect",
                    "Predicted location is not bound to a valid representative identity",
                )
            return Decision(
                "unresolved",
                "Structure location needs identity-specific source adjudication",
            )
    overlaps = [_iou(a, b) for a, b in pairs]
    if any(value is not None and value > 0.7 for value in overlaps):
        return Decision("correct", "Same physical page and source-region IoU > 0.7")
    if reviewed is not None and reviewed.status == "incorrect":
        return reviewed
    if None in overlaps:
        return Decision(
            "unresolved", "A compatible reference occurrence has incomplete geometry"
        )
    return Decision(
        "unresolved",
        "Unlisted source region needs source review or validated alternate reference geometry",
    )


def _presence(prediction: Record, reference: Record, field: str) -> Decision | None:
    p, r = prediction.present(field), reference.present(field)
    if not p and not r:
        return Decision("not_applicable", "Both fields absent; no true positive")
    if not r:
        return Decision("unresolved", "Reference coverage does not establish an error")
    if not p:
        return Decision("incorrect", "Required predicted field is missing")
    return None


def _field_decisions(
    prediction: Record, reference: Record, reviewed: dict[str, Decision]
) -> dict[str, Decision]:
    result = {}
    for field in FIELDS:
        decision = _presence(prediction, reference, field)
        review = reviewed.get(field)
        if (
            review
            and review.status == "not_applicable"
            and (decision is None or decision.status != "not_applicable")
        ):
            raise ValueError("Review cannot mark an applicable field not_applicable")
        if decision is not None:
            # A source-supported error verdict can resolve a reference gap,
            # but cannot create a new correct reference.
            if (
                decision.status == "unresolved"
                and review
                and review.status == "incorrect"
            ):
                decision = review
            result[field] = decision
        else:
            result[field] = review or Decision("unresolved", "Source review required")
            if (
                review is None
                and field in CONTENT_FIELDS[:7]
                and field != "Value"
                and _normalized(prediction.values[field])
                == _normalized(reference.values[field])
            ):
                result[field] = Decision(
                    "correct", "Same extracted field representation"
                )
    value, unit = _value_unit(prediction, reference)
    for field, computed in (("Value", value), ("Unit", unit)):
        review = reviewed.get(field)
        if computed is not None and not (
            computed.status == "correct"
            and review is not None
            and review.status in {"incorrect", "unresolved"}
        ):
            result[field] = computed
    if any(s.error for s in prediction.structures):
        result["inchikey"] = Decision(
            "incorrect", "Invalid/incomplete SMILES or disagreement with supplied key"
        )
    elif prediction.present("inchikey") and reference.present("inchikey"):
        left = {s.inchikey for s in prediction.structures if s.inchikey}
        right = {s.inchikey for s in reference.structures if s.inchikey}
        review = reviewed.get("inchikey")
        if left and left <= right and (review is None or review.status == "correct"):
            result["inchikey"] = Decision(
                "correct", "Complete small-molecule representative identity matches"
            )
        elif (
            not (left and left <= right)
            and reviewed.get("inchikey", Decision("unresolved", "")).status
            != "incorrect"
        ):
            result["inchikey"] = Decision(
                "unresolved",
                "Unlisted identity or component relation requires source review",
            )
    for field in ("Activity_position", "Structure_position"):
        result[field] = _geometry(
            prediction, reference, field, result["inchikey"], reviewed.get(field)
        )
    return result


def _counts(tp: int, predicted: int, reference: int) -> dict:
    if min(tp, predicted, reference) < 0 or tp > min(predicted, reference):
        raise ValueError(
            "True positives must be within prediction and reference counts"
        )
    return {
        "true_positive": tp,
        "false_positive": predicted - tp,
        "false_negative": reference - tp,
        "predicted": predicted,
        "reference": reference,
        "precision": tp / predicted if predicted else None,
        "recall": tp / reference if reference else None,
        "f1": 2 * tp / (predicted + reference) if predicted + reference else None,
    }


def score_records(
    predictions: list[Record],
    references: list[dict],
    alignment: Alignment,
    review: dict,
    evidence: dict[str, dict[str, str]],
    *,
    page_count: int,
) -> dict:
    """Score fixed pairs and source-reviewed extras; withhold all final metrics if pending.

    'review.pairs' contains only frozen matched pairs and optional semantic field
    decisions. Every unpaired prediction needs an explicit incorrect source
    review in 'unmatched_predictions'; otherwise it remains a coverage question.
    Deterministic checks do not require invented semantic citations.
    """
    if type(page_count) is not int or page_count < 1:
        raise ValueError("page_count must be a positive integer")
    if (
        not isinstance(alignment, Alignment)
        or not isinstance(alignment.pairs, tuple)
        or not isinstance(alignment.unresolved, tuple)
    ):
        raise ValueError("Pass the fixed Alignment returned by match_records")
    refs = [_reference_record(raw, page_count) for raw in references]
    if (len(predictions), len(refs)) != (
        alignment.prediction_count,
        alignment.reference_count,
    ):
        raise ValueError("Alignment belongs to different record lists")
    for pair in alignment.pairs + alignment.unresolved:
        if not isinstance(pair, tuple) or len(pair) != 2:
            raise ValueError("Alignment entries must be record-index pairs")
        _index(pair[0], len(predictions), "prediction")
        _index(pair[1], len(refs), "reference")
    if (
        len({p for p, _ in alignment.pairs}) != len(alignment.pairs)
        or len({r for _, r in alignment.pairs}) != len(alignment.pairs)
        or len(set(alignment.unresolved)) != len(alignment.unresolved)
        or set(alignment.pairs) & set(alignment.unresolved)
    ):
        raise ValueError("Alignment must be one-to-one without contradictory entries")
    if alignment.fingerprint != _fingerprint(
        predictions, references, alignment.pairs, alignment.unresolved
    ):
        raise ValueError(
            "Record content, order or fixed correspondence changed after alignment"
        )
    root = _exact_keys(review, {"pairs", "unmatched_predictions"}, "Field review")
    if not isinstance(root["pairs"], list) or not isinstance(
        root["unmatched_predictions"], list
    ):
        raise ValueError("Field review entries must be arrays")
    fixed = set(alignment.pairs)
    reviews = {}
    for item in root["pairs"]:
        item = _exact_keys(
            item, {"prediction", "reference", "fields"}, "Field review pair"
        )
        pair = (
            _index(item["prediction"], len(predictions), "prediction"),
            _index(item["reference"], len(refs), "reference"),
        )
        if pair not in fixed or pair in reviews:
            raise ValueError(
                "Field review must use each fixed matched pair at most once"
            )
        if not isinstance(item["fields"], dict) or not set(item["fields"]) <= set(
            FIELDS
        ):
            raise ValueError("Unknown reviewed field")
        reviews[pair] = {
            f: _review_decision(d, evidence.get(f"{pair[0]}:{pair[1]}", {}))
            for f, d in item["fields"].items()
        }
    unmatched = set(range(len(predictions))) - {p for p, _ in fixed}
    extra_reviews = {}
    for item in root["unmatched_predictions"]:
        item = _exact_keys(
            item, {"prediction", "status", "reason", "evidence"}, "Unmatched prediction"
        )
        index = _index(item["prediction"], len(predictions), "prediction")
        if index not in unmatched or index in extra_reviews:
            raise ValueError(
                "Unmatched review does not identify one unpaired prediction"
            )
        extra_reviews[index] = _review_decision(
            {k: item[k] for k in ("status", "reason", "evidence")},
            evidence.get(f"{index}:unmatched", {}),
        )
        if extra_reviews[index].status == "not_applicable":
            raise ValueError("An emitted measurement cannot be made not_applicable")
    decisions = {
        pair: _field_decisions(
            predictions[pair[0]], refs[pair[1]], reviews.get(pair, {})
        )
        for pair in alignment.pairs
    }
    pending = [
        {"prediction": p, "reference": r, "field": "A0"}
        for p, r in alignment.unresolved
    ]
    pending += [
        {"prediction": p, "reference": r, "field": field}
        for (p, r), fields in decisions.items()
        for field, d in fields.items()
        if d.status == "unresolved"
    ]
    pending += [
        {"prediction": p, "reference": None, "field": "unmatched"}
        for p in sorted(unmatched)
        if extra_reviews.get(p, Decision("unresolved", "")).status != "incorrect"
    ]
    report = {
        "status": "pending_adjudication" if pending else "adjudicated",
        "prediction_count": len(predictions),
        "reference_count": len(refs),
        "pending_decisions": len(pending),
        "pending": pending,
        "metrics": None,
        "matched_pairs": [
            {
                "prediction": p,
                "reference": r,
                "fields": {f: d.as_dict() for f, d in fields.items()},
            }
            for (p, r), fields in decisions.items()
        ],
        "chemical_errors": [
            {"prediction": p, "structure": i, "reason": s.error}
            for p, record in enumerate(predictions)
            for i, s in enumerate(record.structures)
            if s.error
        ],
    }
    if pending:
        return report
    fields = {}
    for field in FIELDS:
        predicted = sum(record.present(field) for record in predictions)
        reference = sum(record.present(field) for record in refs)
        correct = sum(
            ds[field].status == "correct"
            and predictions[p].present(field)
            and refs[r].present(field)
            for (p, r), ds in decisions.items()
        )
        fields[field] = _counts(correct, predicted, reference)
    joint = sum(
        any(ds[f].status != "not_applicable" for f in CONTENT_FIELDS)
        and all(ds[f].status in {"correct", "not_applicable"} for f in CONTENT_FIELDS)
        for ds in decisions.values()
    )
    report["metrics"] = {
        "fields": fields,
        "record": _counts(joint, len(predictions), len(refs)),
    }
    return report
