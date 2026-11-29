"""Behavior tests through the three public functions, with networking forbidden."""

import copy
import json
import socket
import unittest
from dataclasses import replace
from unittest.mock import patch
from evaluate import read_predictions, match_records, score_records

KEY = "LFQSCWFLJHTTHZ-UHFFFAOYSA-N"
OTHER = "BSYNRYMUTXBXSQ-UHFFFAOYSA-N"
ACT = {"pageIndex": 3, "bbox": [0.1, 0.3, 0.8, 0.6]}
BOX = {"pageIndex": 1, "bbox": [0.1, 0.2, 0.4, 0.5]}


def setUpModule():
    for owner, name in [
        (socket.socket, "connect"),
        (socket.socket, "connect_ex"),
        (socket, "create_connection"),
    ]:
        guard = patch.object(
            owner, name, side_effect=AssertionError("Network forbidden")
        )
        guard.start()
        unittest.addModuleCleanup(guard.stop)


def item(**changes):
    value = {
        "substance_code": "Compound 1",
        "indicator": "IC50",
        "value": "100",
        "unit": "nM",
        "experimental_subject": "HEK-293",
        "experimental_target": "EGFR",
        "experimental_method": "TR-FRET",
        "value_source": "Table 1, row Compound 1",
        "activity_location": [copy.deepcopy(ACT)],
        "structure": {
            "components": [{"inchikey": KEY, "smiles": "CCO", **copy.deepcopy(BOX)}]
        },
    }
    value.update(changes)
    return value


def reference(**changes):
    value = {
        "SubstanceCode": "Compound 1",
        "Indicator": "IC50",
        "Value": "100",
        "Unit": "nM",
        "ExperimentalModel": "HEK-293",
        "ExperimentalTarget": "EGFR",
        "ExperimentalMethod": "TR-FRET",
        "Activity_position": [copy.deepcopy(ACT)],
        "structures": [
            {
                "inchikey": KEY,
                "occurrences": [
                    {
                        **copy.deepcopy(BOX),
                        "names": [
                            {
                                "text": "a name",
                                "positions": [{"pageIndex": 2, "bbox": None}],
                            }
                        ],
                    }
                ],
            }
        ],
    }
    value.update(changes)
    return value


def decision(status="correct", quote="Compound 1"):
    return {
        "status": status,
        "reason": "Reviewed source fixture",
        "evidence": [{"id": "source", "quote": quote}],
    }


def pair(p=0, r=0, status="correct"):
    return {"prediction": p, "reference": r, **decision(status)}


def evidence(p=0, r=0):
    return {
        f"{p}:{r}": {"source": "Compound 1; EGFR is epidermal growth factor receptor."}
    }


def read(items):
    return read_predictions(json.dumps({"items": items}), page_count=5)


def run_case(prediction=None, gold=None, fields=None):
    rows, refs, source = read([prediction or item()]), [gold or reference()], evidence()
    aligned = match_records(rows, refs, {"pairs": [pair()]}, source)
    review = {
        "pairs": [{"prediction": 0, "reference": 0, "fields": fields or {}}],
        "unmatched_predictions": [],
    }
    return score_records(rows, refs, aligned, review, source, page_count=5)


class ReaderTests(unittest.TestCase):
    def test_content_locations_duplicates_and_immutable_source(self):
        source = item()
        rows = read([source, source])
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0].values["Value"], "100")
        self.assertEqual(rows[0].activity_positions[0].page, 3)
        self.assertEqual(rows[0].structures[0].positions[0].page, 1)
        self.assertEqual(rows[0].raw, source)
        rows[0].raw["value"] = "changed"
        self.assertEqual(rows[0].values["Value"], "100")
        with self.assertRaises(TypeError):
            rows[0].values["Value"] = "changed"
        self.assertEqual(read([]), [])

    def test_strict_json_rejects_fences_duplicates_constants_comments_and_keys(self):
        text = json.dumps({"items": [item()]})
        fence = chr(96) * 3
        for invalid in [
            fence + "json\n" + text + "\n" + fence,
            "Answer:" + text,
            '{"items":[],"items":[]}',
            '{"items":NaN}',
            '{"items":Infinity}',
            '{"items":[],}',
            '{"items":[]/*comment*/}',
            '{"items":[],"other":0}',
        ]:
            with self.subTest(invalid=invalid[:25]), self.assertRaises(ValueError):
                read_predictions(invalid, page_count=5)

    def test_types_and_coordinates_are_not_repaired(self):
        mutations = [
            ("value", 100),
            ("value", ""),
            ("indicator", []),
            ("activity_location", [{"pageIndex": True, "bbox": None}]),
            ("activity_location", [{"pageIndex": -1, "bbox": None}]),
            ("activity_location", [{"pageIndex": 5, "bbox": None}]),
            ("activity_location", [{"pageIndex": 1, "bbox": [10, 20, 30, 40]}]),
            ("activity_location", [{"pageIndex": 1, "bbox": [0.5, 0.1, 0.4, 0.8]}]),
            ("activity_location", [{"pageIndex": 1, "bbox": [0, 0, 1, 1, 0.9]}]),
        ]
        for field, value in mutations:
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                read([item(**{field: value})])
        wrong = item()
        wrong["ExperimentalTarget"] = wrong.pop("experimental_target")
        with self.assertRaises(ValueError):
            read([wrong])

    def test_smiles_only_derives_full_key(self):
        value = item()
        value["structure"]["components"][0]["inchikey"] = None
        self.assertEqual(read([value])[0].structures[0].inchikey, KEY)

    def test_one_bad_chemical_preserves_other_item_and_all_activity_fields(self):
        bad = item()
        bad["structure"]["components"][0]["smiles"] = "CC(*)O"
        rows, refs = read([item(), bad]), [reference(), reference()]
        self.assertIsNone(rows[0].structures[0].error)
        self.assertIsNotNone(rows[1].structures[0].error)
        self.assertEqual(dict(rows[0].values), dict(rows[1].values))
        self.assertEqual(rows[1].raw, bad)
        source = {**evidence(), **evidence(1, 1)}
        aligned = match_records(rows, refs, {"pairs": [pair(), pair(1, 1)]}, source)
        result = score_records(
            rows,
            refs,
            aligned,
            {"pairs": [], "unmatched_predictions": []},
            source,
            page_count=5,
        )
        self.assertEqual(result["status"], "adjudicated")
        self.assertEqual(result["metrics"]["record"]["true_positive"], 1)
        self.assertEqual(
            result["metrics"]["fields"]["ExperimentalModel"]["true_positive"], 2
        )
        self.assertEqual(result["metrics"]["fields"]["inchikey"]["false_positive"], 1)

    def test_invalid_smiles_only_stays_in_chemical_precision_denominator(self):
        value = item()
        value["structure"]["components"][0].update(inchikey=None, smiles="C~C")
        result = run_case(value)
        self.assertEqual(result["status"], "adjudicated")
        self.assertEqual(result["metrics"]["fields"]["inchikey"]["false_positive"], 1)
        self.assertEqual(result["metrics"]["fields"]["inchikey"]["false_negative"], 1)

    def test_correct_key_cannot_mask_wrong_smiles(self):
        value = item()
        value["structure"]["components"][0]["smiles"] = "CC(=O)Oc1ccccc1C(=O)O"
        result = run_case(value)
        self.assertEqual(
            result["matched_pairs"][0]["fields"]["inchikey"]["status"], "incorrect"
        )
        self.assertEqual(result["metrics"]["record"]["true_positive"], 0)

    def test_occurrences_do_not_lose_identity(self):
        value = item()
        value["structure"]["components"].append(
            {**value["structure"]["components"][0], "pageIndex": 2}
        )
        rows = read([value])
        self.assertEqual([s.positions[0].page for s in rows[0].structures], [1, 2])
        wrong = item()
        wrong["structure"]["components"][0].update(
            inchikey=OTHER, smiles=None, pageIndex=1
        )
        self.assertIsNone(run_case(wrong)["metrics"])


class AlignmentTests(unittest.TestCase):
    def test_global_assignment_maximizes_number_not_greedy_order(self):
        rows, refs = read([item(), item()]), [reference(), reference()]
        source = {**evidence(0, 0), **evidence(0, 1), **evidence(1, 0)}
        aligned = match_records(
            rows, refs, {"pairs": [pair(0, 0), pair(0, 1), pair(1, 0)]}, source
        )
        self.assertEqual(set(aligned.pairs), {(0, 1), (1, 0)})

    def test_unresolved_edge_is_never_assigned_and_blocks_scores(self):
        rows, refs = read([item()]), [reference()]
        uncertain = {**pair(status="unresolved"), "evidence": []}
        aligned = match_records(rows, refs, {"pairs": [uncertain]}, evidence())
        self.assertEqual(aligned.pairs, ())
        result = score_records(
            rows,
            refs,
            aligned,
            {"pairs": [], "unmatched_predictions": []},
            evidence(),
            page_count=5,
        )
        self.assertEqual(result["status"], "pending_adjudication")
        self.assertIsNone(result["metrics"])

    def test_record_swap_or_edit_invalidates_fixed_alignment(self):
        rows, refs = read([item(), item(value="200")]), [
            reference(),
            reference(Value="200"),
        ]
        aligned = match_records(rows, refs, {"pairs": [pair()]}, evidence())
        for predictions, gold in [
            (rows[::-1], refs),
            (rows, refs[::-1]),
            (rows, [reference(Value="101"), refs[1]]),
        ]:
            with self.assertRaisesRegex(ValueError, "changed after alignment"):
                score_records(
                    predictions,
                    gold,
                    aligned,
                    {"pairs": [], "unmatched_predictions": []},
                    evidence(),
                    page_count=5,
                )

    def test_modified_alignment_cannot_inflate_true_positives(self):
        rows, refs = read([item(), item()]), [reference(), reference()]
        aligned = match_records(rows, refs, {"pairs": [pair()]}, evidence())
        malformed = [
            replace(aligned, pairs=((0, 0), (0, 1))),
            replace(aligned, pairs=((0, 0), (1, 0))),
            replace(aligned, pairs=((2, 0),)),
            replace(aligned, pairs=((False, 0),)),
            replace(aligned, unresolved=((0, 0),)),
        ]
        for altered in malformed:
            with self.subTest(alignment=altered), self.assertRaises(ValueError):
                score_records(
                    rows,
                    refs,
                    altered,
                    {"pairs": [], "unmatched_predictions": []},
                    evidence(),
                    page_count=5,
                )

    def test_fixed_correspondence_cannot_be_added_or_unresolved_removed(self):
        rows, refs = read([item()]), [reference()]
        empty = match_records(rows, refs, {"pairs": []}, {})
        pending = match_records(
            rows,
            refs,
            {"pairs": [{**pair(status="unresolved"), "evidence": []}]},
            evidence(),
        )
        for altered in [
            replace(empty, pairs=((0, 0),)),
            replace(pending, unresolved=()),
        ]:
            with self.assertRaisesRegex(ValueError, "changed after alignment"):
                score_records(
                    rows,
                    refs,
                    altered,
                    {"pairs": [], "unmatched_predictions": []},
                    evidence(),
                    page_count=5,
                )

    def test_duplicate_boolean_and_weighted_alignment_rejected(self):
        rows = read([item()])
        for pairs in [
            [pair(), pair()],
            [{**pair(), "prediction": False}],
            [{**pair(), "weight": 10**9}],
        ]:
            with self.subTest(pairs=pairs), self.assertRaises(ValueError):
                match_records(rows, [reference()], {"pairs": pairs}, evidence())

    def test_wrong_value_does_not_select_a_more_convenient_reference(self):
        rows, refs = read([item(value="200")]), [reference(), reference(Value="200")]
        source = {**evidence(), **evidence(0, 1)}
        aligned = match_records(
            rows, refs, {"pairs": [pair(), pair(0, 1, "incorrect")]}, source
        )
        self.assertEqual(aligned.pairs, ((0, 0),))
        result = score_records(
            rows,
            refs,
            aligned,
            {"pairs": [], "unmatched_predictions": []},
            source,
            page_count=5,
        )
        self.assertEqual(
            result["matched_pairs"][0]["fields"]["Value"]["status"], "incorrect"
        )


class ScoringTests(unittest.TestCase):
    def test_no_predictions_leaves_reference_false_negatives(self):
        refs = [reference()]
        aligned = match_records([], refs, {"pairs": []}, {})
        result = score_records(
            [],
            refs,
            aligned,
            {"pairs": [], "unmatched_predictions": []},
            {},
            page_count=5,
        )
        self.assertEqual(result["status"], "adjudicated")
        self.assertEqual(result["prediction_count"], 0)
        self.assertEqual(result["metrics"]["record"]["false_negative"], 1)
        self.assertIsNone(result["metrics"]["record"]["precision"])
        self.assertEqual(result["metrics"]["fields"]["Value"]["false_negative"], 1)

    def test_exact_fields_need_no_invented_semantic_citations(self):
        result = run_case()
        self.assertEqual(result["status"], "adjudicated")
        for field in result["metrics"]["fields"]:
            self.assertEqual(result["metrics"]["fields"][field]["true_positive"], 1)
        self.assertEqual(result["metrics"]["record"]["f1"], 1)

    def test_measurement_conversion_preserves_all_qualifiers(self):
        for value, expected in [
            ("0.1", "100"),
            ("<0.1", "<100"),
            ("≈0.1", "~100"),
            ("0.1±0.01", "100±10"),
            ("0.1-0.2", "100-200"),
        ]:
            result = run_case(item(value=value, unit="uM"), reference(Value=expected))
            self.assertEqual(
                result["matched_pairs"][0]["fields"]["Value"]["status"], "correct"
            )
        for value in ["<100", "100±1", "100-101", "~100"]:
            result = run_case(item(value=value))
            self.assertEqual(
                result["matched_pairs"][0]["fields"]["Value"]["status"], "incorrect"
            )

    def test_tiny_nonzero_measurement_does_not_equal_zero(self):
        result = run_case(item(value="100", unit="fM"), reference(Value="0", Unit="M"))
        self.assertEqual(
            result["matched_pairs"][0]["fields"]["Value"]["status"], "incorrect"
        )

    def test_math_superscript_is_not_digit_concatenation(self):
        result = run_case(item(value="10²"), reference(Value="102"))
        self.assertEqual(
            result["matched_pairs"][0]["fields"]["Value"]["status"], "unresolved"
        )
        self.assertIsNone(result["metrics"])

    def test_extreme_decimal_values_never_become_zero_or_infinite_tp(self):
        for predicted, gold, expected in [
            ("1e-400", "0", "incorrect"),
            ("1e400", "1e401", "incorrect"),
            ("1e-400", "1e-397", "correct"),
            ("1e-9999999", "0", "unresolved"),
        ]:
            result = run_case(
                item(value=predicted, unit="M"),
                reference(Value=gold, Unit="mM"),
                fields={"Value": decision("correct")},
            )
            self.assertEqual(
                result["matched_pairs"][0]["fields"]["Value"]["status"], expected
            )
            if expected == "unresolved":
                self.assertIsNone(result["metrics"])

    def test_tiny_uncertainty_is_not_lost_to_temperature_offset(self):
        for spread, expected in [("0", "incorrect"), ("1e-40", "correct")]:
            result = run_case(
                item(value="0±1e-40", unit="degC"),
                reference(Value="273.15±" + spread, Unit="K"),
            )
            self.assertEqual(
                result["matched_pairs"][0]["fields"]["Value"]["status"], expected
            )

    def test_explicit_semantic_uncertainty_is_not_replaced_by_literal_equality(self):
        result = run_case(
            fields={
                "ExperimentalModel": {
                    "status": "unresolved",
                    "reason": "Group cannot be verified",
                    "evidence": [],
                }
            }
        )
        self.assertIsNone(result["metrics"])

    def test_affine_conversion_converts_uncertainty_as_delta(self):
        result = run_case(
            item(value="0±1", unit="degC"), reference(Value="273.15±1", Unit="K")
        )
        self.assertEqual(
            result["matched_pairs"][0]["fields"]["Value"]["status"], "correct"
        )

    def test_locale_and_unit_role_ambiguity_stays_unresolved(self):
        for value, gold in [
            (item(value="0,5"), reference(Value="0.5")),
            (item(value="1", unit="fold"), reference(Value="100", Unit="%")),
        ]:
            self.assertIsNone(run_case(value, gold)["metrics"])
        result = run_case(item(unit="mg/kg"), reference(Unit="mg/mL"))
        self.assertEqual(
            result["matched_pairs"][0]["fields"]["Unit"]["status"], "incorrect"
        )

    def test_na_is_not_true_and_has_no_field_tp(self):
        result = run_case(
            item(experimental_target=None), reference(ExperimentalTarget=None)
        )
        self.assertEqual(
            result["matched_pairs"][0]["fields"]["ExperimentalTarget"]["status"],
            "not_applicable",
        )
        self.assertEqual(
            result["metrics"]["fields"]["ExperimentalTarget"]["true_positive"], 0
        )
        self.assertEqual(
            result["metrics"]["fields"]["ExperimentalTarget"]["reference"], 0
        )

    def test_missing_prediction_is_fn_but_missing_gold_is_not_automatic_fp(self):
        result = run_case(item(experimental_target=None))
        self.assertEqual(
            result["metrics"]["fields"]["ExperimentalTarget"]["false_negative"], 1
        )
        self.assertIsNone(run_case(gold=reference(ExperimentalTarget=None))["metrics"])

    def test_semantic_review_must_use_scoped_quotes_and_valid_applicability(self):
        value = item(experimental_target="epidermal growth factor receptor")
        result = run_case(value, fields={"ExperimentalTarget": decision()})
        self.assertEqual(
            result["metrics"]["fields"]["ExperimentalTarget"]["true_positive"], 1
        )
        for invalid in [
            {**decision(), "evidence": [{"id": "other", "quote": "Compound 1"}]},
            {**decision(), "evidence": [{"id": "source", "quote": "fabricated"}]},
            {**decision(), "evidence": []},
            {**decision(), "status": "not_applicable", "evidence": []},
        ]:
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                run_case(value, fields={"ExperimentalTarget": invalid})

    def test_missing_prediction_location_fails_reference_gap_stays_unresolved(self):
        for locations in [
            [],
            [{"pageIndex": None, "bbox": None}],
            [{"pageIndex": 3, "bbox": None}],
            [{"pageIndex": None, "bbox": ACT["bbox"]}],
        ]:
            result = run_case(item(activity_location=locations))
            self.assertEqual(
                result["matched_pairs"][0]["fields"]["Activity_position"]["status"],
                "incorrect",
            )
            self.assertEqual(
                result["metrics"]["fields"]["Activity_position"]["false_negative"], 1
            )
        self.assertIsNone(
            run_case(
                gold=reference(Activity_position=[{"pageIndex": 3, "bbox": None}])
            )["metrics"]
        )

    def test_geometry_requires_same_page_and_strict_overlap(self):
        gold = reference(Activity_position=[{"pageIndex": 0, "bbox": [0, 0, 1, 1]}])
        for page, right, expected in [
            (0, 0.7, "unresolved"),
            (0, 0.71, "correct"),
            (1, 1, "unresolved"),
        ]:
            result = run_case(
                item(activity_location=[{"pageIndex": page, "bbox": [0, 0, right, 1]}]),
                gold,
            )
            self.assertEqual(
                result["matched_pairs"][0]["fields"]["Activity_position"]["status"],
                expected,
            )

    def test_name_page_only_alternative_is_preserved_as_reference_gap(self):
        value = item()
        value["structure"]["components"][0]["pageIndex"] = 2
        result = run_case(value)
        self.assertEqual(
            result["matched_pairs"][0]["fields"]["Structure_position"]["status"],
            "unresolved",
        )
        self.assertIsNone(result["metrics"])

    def test_structure_position_cannot_borrow_another_identitys_box(self):
        gold = reference()
        gold["structures"].append(
            {
                "inchikey": OTHER,
                "occurrences": [{"pageIndex": 4, "bbox": BOX["bbox"], "names": []}],
            }
        )
        value = item()
        value["structure"]["components"][0]["pageIndex"] = 4
        result = run_case(
            value, gold, fields={"Structure_position": decision("incorrect")}
        )
        self.assertEqual(
            result["matched_pairs"][0]["fields"]["Structure_position"]["status"],
            "incorrect",
        )

    def test_geometry_miss_requires_source_review_before_fp_or_fn(self):
        value = item(activity_location=[{"pageIndex": 4, "bbox": ACT["bbox"]}])
        pending = run_case(value)
        self.assertIsNone(pending["metrics"])
        wrong = run_case(value, fields={"Activity_position": decision("incorrect")})
        self.assertEqual(
            wrong["metrics"]["fields"]["Activity_position"]["false_positive"], 1
        )
        self.assertEqual(
            wrong["metrics"]["fields"]["Activity_position"]["false_negative"], 1
        )

    def test_valid_alternate_geometry_requires_reference_then_fresh_matching(self):
        alternate = {"pageIndex": 4, "bbox": ACT["bbox"]}
        value = item(activity_location=[alternate])
        self.assertIsNone(
            run_case(value, fields={"Activity_position": decision("correct")})[
                "metrics"
            ]
        )
        expanded = reference(Activity_position=[ACT, alternate])
        result = run_case(value, expanded)
        self.assertEqual(
            result["metrics"]["fields"]["Activity_position"]["true_positive"], 1
        )

    def test_source_review_can_establish_wrong_geometry_even_when_reference_missing(
        self,
    ):
        for positions in [[], [{"pageIndex": 3, "bbox": None}]]:
            result = run_case(
                gold=reference(Activity_position=positions),
                fields={"Activity_position": decision("incorrect")},
            )
            self.assertEqual(result["status"], "adjudicated")
            self.assertEqual(
                result["metrics"]["fields"]["Activity_position"]["false_positive"], 1
            )

    def test_combined_regimen_only_scores_complete_small_molecule_representative(self):
        name = "Compound 1 + anti-PD-1 antibody"
        result = run_case(item(substance_code=name), reference(SubstanceCode=name))
        self.assertEqual(result["metrics"]["fields"]["inchikey"]["true_positive"], 1)
        self.assertEqual(result["metrics"]["record"]["true_positive"], 1)

    def test_unmatched_prediction_not_fp_until_source_review(self):
        rows, refs = read([item(), item()]), [reference()]
        aligned = match_records(rows, refs, {"pairs": [pair()]}, evidence())
        self.assertIsNone(
            score_records(
                rows,
                refs,
                aligned,
                {"pairs": [], "unmatched_predictions": []},
                evidence(),
                page_count=5,
            )["metrics"]
        )
        source = {**evidence(), "1:unmatched": {"source": "Compound 1"}}
        extra = {"prediction": 1, **decision("incorrect")}
        result = score_records(
            rows,
            refs,
            aligned,
            {"pairs": [], "unmatched_predictions": [extra]},
            source,
            page_count=5,
        )
        self.assertEqual(result["metrics"]["fields"]["Value"]["false_positive"], 1)
        self.assertEqual(result["metrics"]["record"]["false_positive"], 1)

    def test_fields_cannot_rematch_or_mark_missing_prediction_na(self):
        rows, refs = read([item(experimental_target=None)]), [reference(), reference()]
        aligned = match_records(rows, refs, {"pairs": [pair()]}, evidence())
        reviews = [
            {
                "pairs": [{"prediction": 0, "reference": 1, "fields": {}}],
                "unmatched_predictions": [],
            },
            {
                "pairs": [
                    {
                        "prediction": 0,
                        "reference": 0,
                        "fields": {
                            "ExperimentalTarget": {
                                **decision("not_applicable"),
                                "evidence": [],
                            }
                        },
                    }
                ],
                "unmatched_predictions": [],
            },
        ]
        for review in reviews:
            with self.assertRaises(ValueError):
                score_records(rows, refs, aligned, review, evidence(), page_count=5)


if __name__ == "__main__":
    unittest.main(verbosity=2)
