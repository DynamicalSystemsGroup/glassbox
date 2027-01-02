"""THROWAWAY SPIKE (S0/WP7-U5): the PROJECTION side (B9): what a later projector is given from the drafter's side, namely the text the drafter wrote. It is carried
beside the reflection in the reply and is never an input of it: `reflection.py` imports nothing from this module (`run.sh b9-separation`). It decides nothing."""

from __future__ import annotations


def projection_input(source_text: str) -> dict:
    return {"source_text": source_text, "note": "the drafter's text; the reflection does not read it"}
