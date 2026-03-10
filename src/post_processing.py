import logging
import re
from typing import Dict, List

import pandas as pd


LOGGER = logging.getLogger(__name__)


class EntityPostProcessor:
    """Rule-based cleanup and validation for legal contract entities."""

    def __init__(self, termination_min_length: int = 25):
        self.termination_min_length = termination_min_length

    def process(self, entities: List[Dict]) -> Dict[str, List[str]]:
        party_names: List[str] = []
        dates: List[str] = []
        amounts: List[str] = []
        termination_clauses: List[str] = []

        for ent in entities:
            label = ent.get("label")
            text = str(ent.get("text", "")).strip()
            if not text:
                continue

            if label == "DATE":
                normalized = self._normalize_date(text)
                if normalized:
                    dates.append(normalized)
                continue

            if label == "AMOUNT":
                amount = self._normalize_amount(text)
                if amount:
                    amounts.append(amount)
                continue

            if label == "PARTY_NAME":
                party = self._clean_party_name(text)
                if party:
                    party_names.append(party)
                continue

            if label == "TERMINATION_CLAUSE":
                clause = self._validate_termination_clause(text)
                if clause:
                    termination_clauses.append(clause)

        result = {
            "party_names": self._dedupe(party_names),
            "dates": self._dedupe(dates),
            "amounts": self._dedupe(amounts),
            "termination_clauses": self._dedupe(termination_clauses),
        }
        LOGGER.info(
            "event=post_processing_completed party_count=%d date_count=%d amount_count=%d clause_count=%d",
            len(result["party_names"]),
            len(result["dates"]),
            len(result["amounts"]),
            len(result["termination_clauses"]),
        )
        return result

    @staticmethod
    def _normalize_date(raw_text: str) -> str | None:
        try:
            parsed = pd.to_datetime(raw_text, errors="coerce", utc=False)
        except Exception:
            return None
        if pd.isna(parsed):
            return None
        return parsed.strftime("%Y-%m-%d")

    @staticmethod
    def _normalize_amount(raw_text: str) -> str | None:
        # Must include an explicit currency symbol to qualify.
        if not re.search(r"[\$\u20ac\u00a3\u20b9]", raw_text):
            return None
        value = re.sub(r"\s+", "", raw_text)
        return value

    @staticmethod
    def _clean_party_name(raw_text: str) -> str | None:
        noise_tokens = {
            "between",
            "and",
            "the",
            "party",
            "parties",
            "agreement",
            "this",
        }
        cleaned = re.sub(r"[^A-Za-z0-9&,\.\- ]+", " ", raw_text)
        words = [w for w in cleaned.split() if w.lower() not in noise_tokens]
        if len(words) < 1:
            return None
        party = " ".join(words).strip(" ,.-")
        return party if len(party) >= 3 else None

    def _validate_termination_clause(self, text: str) -> str | None:
        normalized = " ".join(text.split())
        if len(normalized) < self.termination_min_length:
            return None
        return normalized

    @staticmethod
    def _dedupe(values: List[str]) -> List[str]:
        seen = set()
        output = []
        for value in values:
            key = value.lower()
            if key in seen:
                continue
            seen.add(key)
            output.append(value)
        return output

