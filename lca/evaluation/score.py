"""Score candidate lists from one complete patent per input."""
import argparse
import json
import re
import unicodedata
from pathlib import Path

from rdkit import Chem

ROOT = Path(__file__).resolve().parents[1]


def load_records(path):
    records = {}
    for line_no, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        if not line.strip():
            continue
        record = json.loads(line)
        key = record["publication_number"]
        if key in records:
            raise ValueError(f"{path}:{line_no}: duplicate publication {key}")
        records[key] = record
    return records


def label(value):
    if not isinstance(value, str):
        return ""
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


def seq_number(value):
    if isinstance(value, int) and not isinstance(value, bool):
        return value if value > 0 else None
    match = re.fullmatch(r"(?:seq\s*id\s*(?:no\.?)?\s*[:.]?\s*)?(\d+)", label(value))
    return int(match[1]) if match else None


def sequence(value):
    return "".join(value.split()).upper() if isinstance(value, str) else ""


def antibody_structure_matches(candidate, ref):
    expected_ids = ref["target"]["sequence_ids"]
    ids = candidate.get("sequence_ids")
    submitted = candidate.get("structure")
    if not isinstance(ids, dict) or not isinstance(submitted, dict):
        return False
    if ids.keys() != expected_ids.keys() or submitted.keys() != expected_ids.keys():
        return False
    return all(seq_number(ids[role]) == seq_number(number)
               and sequence(submitted[role]) == sequence(ref["structure"][role])
               for role, number in expected_ids.items())


def structure_matches(pred, ref):
    if not isinstance(pred, dict):
        return False
    target = ref["structure"]
    smiles = pred.get("smiles")
    if not isinstance(smiles, str) or not smiles.strip():
        return False
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        return False
    expected = Chem.MolFromSmiles(target["smiles"])
    return Chem.MolToSmiles(mol, isomericSmiles=True) == Chem.MolToSmiles(expected, isomericSmiles=True)


def evaluate(refs, predictions):
    unknown = predictions.keys() - refs.keys()
    if unknown:
        raise ValueError(f"Unknown publications: {sorted(unknown)}")
    report = {}
    for pn, ref in refs.items():
        candidates = predictions.get(pn, {"candidates": []})["candidates"]
        if not isinstance(candidates, list) or not all(isinstance(c, dict) for c in candidates):
            raise ValueError(f"{pn}: candidates must be an array of objects")
        target = ref["target"]
        codes = {label(c) for c in target["candidate_codes"]}
        identity_hit = False
        structure_hit = False
        for candidate in candidates[:10]:
            if label(candidate.get("candidate_code")) not in codes:
                continue
            if ref["molecule_type"] == "antibody":
                extraction_ok = antibody_structure_matches(candidate, ref)
            else:
                extraction_ok = structure_matches(candidate.get("structure"), ref)
            identity_hit = True
            if extraction_ok:
                structure_hit = True
                break
        report[pn] = {"identity_hit": identity_hit,
                      "structure_sequence_hit": structure_hit if identity_hit else None}

    def hit_rate(hits, total):
        return {"hits": hits, "total": total, "rate": hits / total if total else None}

    results = {}
    for group in ("all", "small_molecule", "antibody"):
        selected = [item for pn, item in report.items()
                    if group == "all" or refs[pn]["molecule_type"] == group
                    or (group == "small_molecule" and refs[pn]["molecule_type"] == "PROTAC")]
        identified = sum(item["identity_hit"] for item in selected)
        extracted = sum(item["structure_sequence_hit"] is True for item in selected)
        results[group] = {
            "identity_hit_rate": hit_rate(identified, len(selected)),
            "structure_sequence_hit_rate": hit_rate(extracted, identified),
        }
    return {"summary": results, "per_publication": report}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("predictions", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = evaluate(load_records(ROOT / "data/test.jsonl"), load_records(args.predictions))
    if args.output:
        args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result["summary"], indent=2))
