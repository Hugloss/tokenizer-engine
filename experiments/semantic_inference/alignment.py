"""Align case-labelled predictions before nominal evaluation."""
from metrics import evaluate, paired


def _index(rows):
    result = {}
    for case_id, label in rows:
        if type(case_id) is not str or not case_id.strip():
            raise ValueError("nonempty string case identifier required")
        if case_id in result:
            raise ValueError("duplicate case identifier")
        result[case_id] = label
    if not result:
        raise ValueError("empty case population")
    return result


def _aligned(reference, predictions):
    index = _index(predictions)
    if index.keys() != reference.keys():
        raise ValueError("prediction case population differs from reference")
    return tuple(index[key] for key in reference)


def evaluate_cases(reference, predictions, labels):
    reference = _index(reference)
    return evaluate(tuple(reference.values()), _aligned(reference, predictions), labels)


def paired_cases(reference, baseline, challenger, labels):
    reference = _index(reference)
    return paired(tuple(reference.values()), _aligned(reference, baseline),
                  _aligned(reference, challenger), labels)
