"""Pilot inference boundary: gold annotations never enter model inputs."""
from dataclasses import dataclass

@dataclass(frozen=True, slots=True)
class InferenceInput:
    text: str

def inference_input(row) -> InferenceInput:
    text = row["text"]
    if type(text) is not str or not text.strip():
        raise ValueError("expected nonempty original sentence")
    return InferenceInput(text)
