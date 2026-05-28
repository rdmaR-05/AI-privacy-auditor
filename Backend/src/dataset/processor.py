import re
import pandas as pd
import pymongo
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional


# ---------------------------------------------------------------------------
# PII detection patterns (deterministic, regex-based)
# ---------------------------------------------------------------------------
PII_PATTERNS: Dict[str, str] = {
    "EMAIL":       r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}",
    "SSN":         r"\b\d{3}-\d{2}-\d{4}\b",
    "PHONE":       r"\b(\+\d{1,2}\s?)?\(?\d{3}\)?[\s.\-]\d{3}[\s.\-]\d{4}\b",
    "CREDIT_CARD": r"\b(?:\d{4}[\s\-]?){3}\d{4}\b",
    "IP_ADDRESS":  r"\b(?:\d{1,3}\.){3}\d{1,3}\b",
    "DOB":         r"\b\d{2}[/\-]\d{2}[/\-]\d{4}\b",
    "PASSPORT":    r"\b[A-Z]{1,2}\d{6,9}\b",
    "IBAN":        r"\b[A-Z]{2}\d{2}[A-Z0-9]{4}\d{7,19}\b",
}

# Column names that are known quasi-identifiers even without regex evidence
QUASI_ID_NAMES = {
    "age", "zip", "zipcode", "postal_code", "postalcode",
    "gender", "sex", "race", "ethnicity", "religion",
    "city", "state", "country", "region", "district",
    "occupation", "job", "salary", "income", "marital_status",
    "nationality", "dob", "birthdate", "birth_date", "birthday",
}

# Column names that are almost certainly direct identifiers
DIRECT_ID_NAMES = {
    "ssn", "social_security", "passport", "license",
    "credit_card", "card_number", "account_number",
    "national_id", "tax_id", "employee_id",
}


# ---------------------------------------------------------------------------
# Column-level pre-scan result
# ---------------------------------------------------------------------------
@dataclass
class ColumnProfile:
    pii_flags: List[str] = field(default_factory=list)       # e.g. ["CONFIRMED_PII:EMAIL"]
    uniqueness_ratio: float = 0.0                             # 0.0 – 1.0
    null_ratio: float = 0.0
    name_flags: List[str] = field(default_factory=list)       # flags from column name heuristics
    is_high_risk: bool = False                                 # True if any flag was found

    def to_flag_string(self) -> str:
        all_flags = self.pii_flags + self.name_flags
        parts = []
        if all_flags:
            parts.append("; ".join(all_flags))
        parts.append(f"uniqueness={self.uniqueness_ratio:.0%}")
        parts.append(f"nulls={self.null_ratio:.0%}")
        return " | ".join(parts)


# ---------------------------------------------------------------------------
# Core schema summary (shared by all processors)
# ---------------------------------------------------------------------------
@dataclass
class SchemaSummary:
    columns: List[str]
    dtypes: Dict[str, str]
    samples: Dict[str, List[Any]]
    profiles: Dict[str, ColumnProfile] = field(default_factory=dict)  # NEW: per-column risk profiles

    # ------------------------------------------------------------------
    # Internal: build per-column profile from samples + column name
    # ------------------------------------------------------------------
    def _profile_column(self, col: str) -> ColumnProfile:
        sample_vals = self.samples.get(col, [])
        profile = ColumnProfile()

        # 1. Regex scan on actual sample values
        for pii_type, pattern in PII_PATTERNS.items():
            hits = [v for v in sample_vals if re.search(pattern, str(v))]
            if hits:
                profile.pii_flags.append(
                    f"CONFIRMED_PII:{pii_type} (regex matched {len(hits)}/{len(sample_vals)} samples)"
                )

        # 2. Uniqueness ratio — all samples unique = likely an identifier column
        if sample_vals:
            profile.uniqueness_ratio = len(set(str(v) for v in sample_vals)) / len(sample_vals)
            if profile.uniqueness_ratio == 1.0 and len(sample_vals) >= 3:
                profile.pii_flags.append("HIGH_UNIQUENESS:all samples distinct — likely direct identifier")

        # 3. Column name heuristics (case-insensitive, handles dot-notation from Mongo)
        col_normalised = col.lower().replace(".", "_").replace(" ", "_")

        if any(qi in col_normalised for qi in DIRECT_ID_NAMES):
            profile.name_flags.append("DIRECT_IDENTIFIER:column name matches known PII field")

        elif any(qi in col_normalised for qi in QUASI_ID_NAMES):
            profile.name_flags.append("QUASI_IDENTIFIER:column name matches known quasi-identifier")

        profile.is_high_risk = bool(profile.pii_flags or profile.name_flags)
        return profile

    # ------------------------------------------------------------------
    # Build profiles for all columns (called once after construction)
    # ------------------------------------------------------------------
    def build_profiles(self) -> "SchemaSummary":
        self.profiles = {col: self._profile_column(col) for col in self.columns}
        return self

    # ------------------------------------------------------------------
    # Original plain-text formatter (kept for backwards compatibility)
    # ------------------------------------------------------------------
    def to_text_for_llm(self) -> str:
        text = "Dataset Schema:\n"
        for col in self.columns:
            dtype = self.dtypes[col]
            sample_vals = ", ".join([str(x) for x in self.samples[col]])
            text += f"- Column: '{col}' (Type: {dtype})\n  Samples: [{sample_vals}]\n"
        return text

    # ------------------------------------------------------------------
    # NEW: enriched formatter — pre-scan flags injected into schema text
    # ------------------------------------------------------------------
    def to_enriched_text_for_llm(self) -> str:
        if not self.profiles:
            self.build_profiles()

        lines = ["Dataset Schema (pre-analyzed by deterministic scanner):\n"]
        high_risk_cols = [c for c, p in self.profiles.items() if p.is_high_risk]

        if high_risk_cols:
            lines.append(
                f"⚑ Pre-scan summary: {len(high_risk_cols)} high-risk column(s) detected "
                f"before LLM analysis: {', '.join(high_risk_cols)}\n"
            )

        for col in self.columns:
            dtype = self.dtypes[col]
            sample_vals = self.samples[col]
            profile = self.profiles.get(col, ColumnProfile())

            sample_str = ", ".join([str(x) for x in sample_vals])
            flag_line = ""
            if profile.is_high_risk:
                flag_line = f"\n  ⚑ Pre-scan flags: {profile.to_flag_string()}"

            lines.append(
                f"- Column: '{col}' (Type: {dtype}){flag_line}\n"
                f"  Samples: [{sample_str}]\n"
            )

        return "\n".join(lines)

    # ------------------------------------------------------------------
    # Convenience: list only high-risk columns (used by LLMAuditor)
    # ------------------------------------------------------------------
    def high_risk_columns(self) -> Dict[str, ColumnProfile]:
        if not self.profiles:
            self.build_profiles()
        return {c: p for c, p in self.profiles.items() if p.is_high_risk}


# ---------------------------------------------------------------------------
# File-based processor (CSV / Excel)
# ---------------------------------------------------------------------------
class DatasetProcessor:

    @staticmethod
    def process(file_path: str, max_rows: int = 5) -> SchemaSummary:
        # Load — specific exceptions only, no bare except
        try:
            df = pd.read_csv(file_path)
        except (pd.errors.ParserError, UnicodeDecodeError, ValueError):
            try:
                df = pd.read_excel(file_path)
            except Exception as e:
                raise ValueError(f"Could not parse file as CSV or Excel: {file_path}") from e

        columns = df.columns.tolist()
        dtypes = {col: str(df[col].dtype) for col in columns}
        samples: Dict[str, List[Any]] = {}

        for col in columns:
            valid_samples = df[col].dropna().unique()[:max_rows]
            clean: List[Any] = []
            for val in valid_samples:
                s_val = str(val)
                clean.append(s_val[:47] + "..." if len(s_val) > 50 else s_val)
            samples[col] = clean

        # Build + return enriched summary
        return SchemaSummary(
            columns=columns,
            dtypes=dtypes,
            samples=samples,
        ).build_profiles()


# ---------------------------------------------------------------------------
# MongoDB processor
# ---------------------------------------------------------------------------
class MongoDatasetProcessor:

    @staticmethod
    def process(uri: str, max_rows: int = 5) -> SchemaSummary:
        client = pymongo.MongoClient(uri)

        try:
            db = client.get_default_database()
        except pymongo.errors.ConfigurationError:
            excluded = {"admin", "config", "local"}
            db_names = [n for n in client.list_database_names() if n not in excluded]
            if not db_names:
                return SchemaSummary(columns=[], dtypes={}, samples={}).build_profiles()
            db = client[db_names[0]]

        columns: List[str] = []
        dtypes: Dict[str, str] = {}
        samples: Dict[str, List[Any]] = {}

        for coll_name in db.list_collection_names():
            collection = db[coll_name]
            docs = list(collection.find().limit(max_rows))

            for doc in docs:
                for key, val in doc.items():
                    # Skip internal MongoDB _id — not real schema data
                    if key == "_id":
                        continue

                    col = f"{coll_name}.{key}"

                    if col not in columns:
                        columns.append(col)
                        dtypes[col] = type(val).__name__
                        samples[col] = []

                    s_val = str(val)
                    if len(s_val) > 50:
                        s_val = s_val[:47] + "..."

                    if len(samples[col]) < max_rows and s_val not in samples[col]:
                        samples[col].append(s_val)

        return SchemaSummary(
            columns=columns,
            dtypes=dtypes,
            samples=samples,
        ).build_profiles()