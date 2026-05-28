import os
import json
import re as _re
from openai import OpenAI
from pydantic import BaseModel, Field, validator
from typing import List, Dict, Any, Optional

from config import OLLAMA_BASE_URL, LLM_MODEL
from src.dataset.processor import SchemaSummary, ColumnProfile

class SensitiveField(BaseModel):
    field: str
    classification: str
    recommended_action: str
    reason: str
    confidence_score: int = Field(default=50, ge=0, le=100)
    detected_by: str = Field(default="llm")

    @validator("confidence_score", pre=True, always=True)
    def clamp(cls, v):
        try:
            return max(0, min(100, int(v)))
        except (TypeError, ValueError):
            return 50


class Violation(BaseModel):
    regulation: str = "General Data Privacy"
    clause: str = "General Principle"
    violation: str
    confidence_score: int = Field(default=50, ge=0, le=100)
    fields: List[str] = Field(default_factory=list)

    @validator("confidence_score", pre=True, always=True)
    def clamp(cls, v):
        try:
            return max(0, min(100, int(v)))
        except (TypeError, ValueError):
            return 50


class PotentialAttack(BaseModel):
    name: str
    description: str
    risk_factors: str = ""
    affected_fields: List[str] = Field(default_factory=list)


class AuditReport(BaseModel):
    summary: str
    risk_level: str
    sensitive_fields: List[SensitiveField]
    violations: List[Violation]
    potential_attacks: List[PotentialAttack]
    pre_scan_flags_count: int = 0
    methodology_note: str = (
        "Analysis combines deterministic regex pre-scanning (confidence=100) "
        "with LLM reasoning grounded in retrieved regulatory context."
    )


class LLMAuditor:

    def __init__(self):
        self.client = OpenAI(
            base_url=OLLAMA_BASE_URL, 
            api_key=os.getenv("GROQ_API_KEY") 
        )
    def analyze(
        self,
        summary: SchemaSummary,
        retrieved_context: str,
        regulation_target: str = "General Data Privacy",
    ) -> AuditReport:

        schema_text = summary.to_enriched_text_for_llm()
        high_risk   = summary.high_risk_columns()

        if not retrieved_context or not retrieved_context.strip():
            retrieved_context = self._baseline_context(regulation_target)
            print("[LLMAuditor] WARNING: retrieved_context empty — using built-in baseline.")

        fields_raw, violations_raw = self._call_fields_and_violations(
            schema_text, retrieved_context, regulation_target, high_risk
        )
        field_names = [f.get("field", "") for f in fields_raw]
        summary_str, risk_level, attacks_raw = self._call_summary_and_attacks(
            field_names, retrieved_context, regulation_target
        )
        sensitive_fields = self._parse_sensitive_fields(fields_raw)
        violations       = self._parse_violations(violations_raw)
        attacks          = self._parse_attacks(attacks_raw)

        print(f"[LLMAuditor] Final counts — "
              f"fields={len(sensitive_fields)}, violations={len(violations)}, attacks={len(attacks)}, "
              f"risk={risk_level}")

        report = AuditReport(
            summary=summary_str,
            risk_level=risk_level,
            sensitive_fields=sensitive_fields,
            violations=violations,
            potential_attacks=attacks,
            pre_scan_flags_count=len(high_risk),
        )

        return self._merge_prescan_findings(report, high_risk)
    def analyze_raw(
        self,
        schema_text: str,
        retrieved_context: str,
        regulation_target: str = "General Data Privacy",
    ) -> AuditReport:
        if not retrieved_context or not retrieved_context.strip():
            retrieved_context = self._baseline_context(regulation_target)

        fields_raw, violations_raw = self._call_fields_and_violations(
            schema_text, retrieved_context, regulation_target, {}
        )
        field_names = [f.get("field", "") for f in fields_raw]
        summary_str, risk_level, attacks_raw = self._call_summary_and_attacks(
            field_names, retrieved_context, regulation_target
        )
        return AuditReport(
            summary=summary_str,
            risk_level=risk_level,
            sensitive_fields=self._parse_sensitive_fields(fields_raw),
            violations=self._parse_violations(violations_raw),
            potential_attacks=self._parse_attacks(attacks_raw),
            pre_scan_flags_count=0,
        )
    def _call_fields_and_violations(
        self,
        schema_text: str,
        retrieved_context: str,
        regulation_target: str,
        high_risk: Dict[str, "ColumnProfile"],
    ):
        reg_upper = regulation_target.upper()
        extra = self._regulation_extra(reg_upper)

        prescan_cols = ", ".join(high_risk.keys()) if high_risk else "none"

        system = (
            f"You are a data privacy auditor. Regulation: {regulation_target}.\n"
            f"{extra}"
            f"Pre-scanned high-risk columns (treat as confirmed, confidence=100): {prescan_cols}\n\n"
            "Output ONLY this JSON — no prose, no markdown:\n"
            "{\n"
            '  "sensitive_fields": [\n'
            '    {"field":"col","classification":"Direct PII|Quasi-Identifier|PHI|Financial",\n'
            '     "recommended_action":"specific technique","reason":"why sensitive",\n'
            '     "confidence_score":95,"detected_by":"llm"}\n'
            "  ],\n"
            '  "violations": [\n'
            '    {"regulation":"reg name","clause":"article/section",\n'
            '     "violation":"what is violated and why","confidence_score":90,\n'
            '     "fields":["col1","col2"]}\n'
            "  ]\n"
            "}\n"
            "Rules:\n"
            "- Every pre-scanned column MUST appear in sensitive_fields with confidence_score=100.\n"
            "- Produce AT LEAST ONE violation grounded in the legal context.\n"
            "- Every violation object MUST have all 5 keys: regulation, clause, violation, confidence_score, fields.\n"
        )

        user = (
            f"DATASET SCHEMA:\n{schema_text}\n\n"
            f"LEGAL CONTEXT:\n{retrieved_context}\n\n"
            "Return only the JSON with sensitive_fields and violations arrays."
        )

        raw = self._call_llm("fields_violations", system, user)
        return raw.get("sensitive_fields", []), raw.get("violations", [])

    def _call_summary_and_attacks(
        self,
        field_names: List[str],
        retrieved_context: str,
        regulation_target: str,
    ):
        fields_str = ", ".join(field_names) if field_names else "none identified"

        system = (
            f"You are a data privacy risk analyst. Regulation: {regulation_target}.\n"
            "Output ONLY this JSON — no prose, no markdown:\n"
            "{\n"
            '  "summary": "2-3 sentence executive summary of the overall risk",\n'
            '  "risk_level": "Critical|High|Medium|Low",\n'
            '  "potential_attacks": [\n'
            '    {"name":"attack name","description":"how it works against this dataset",\n'
            '     "risk_factors":"what makes this dataset vulnerable",\n'
            '     "affected_fields":["col1","col2"]}\n'
            "  ]\n"
            "}\n"
            "Rules:\n"
            "- risk_level must be exactly one of: Critical, High, Medium, Low.\n"
            "- Produce AT LEAST TWO realistic potential_attacks for the given fields.\n"
            "- Every attack object MUST have all 4 keys: name, description, risk_factors, affected_fields.\n"
            "- affected_fields must be a JSON array of strings, never a plain string.\n"
        )

        user = (
            f"The dataset contains these sensitive fields: {fields_str}\n\n"
            f"LEGAL CONTEXT:\n{retrieved_context}\n\n"
            "Return only the JSON with summary, risk_level, and potential_attacks."
        )

        raw = self._call_llm("summary_attacks", system, user)

        summary_str = raw.get("summary", "Risk analysis unavailable.")
        risk_level  = raw.get("risk_level", "Unknown")

        risk_level = self._normalise_risk_level(risk_level)

        attacks_raw = raw.get("potential_attacks", [])
        return summary_str, risk_level, attacks_raw

    def _call_llm(self, call_label: str, system: str, user: str) -> Dict[str, Any]:
        raw_content = ""
        try:
            response = self.client.chat.completions.create(
                model=LLM_MODEL,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user",   "content": user},
                ],
                temperature=0.0,
                response_format={"type": "json_object"},
            )
            raw_content = response.choices[0].message.content or ""
            print(f"[LLMAuditor:{call_label}] Raw (first 400 chars):\n{raw_content[:400]}\n")

            parsed = self._safe_parse_json(raw_content)
            print(f"[LLMAuditor:{call_label}] Keys returned: {list(parsed.keys())}")
            return parsed

        except Exception as e:
            print(f"[LLMAuditor:{call_label}] Call failed: {type(e).__name__}: {e}")
            if raw_content:
                print(f"[LLMAuditor:{call_label}] Raw content was:\n{raw_content}")
            return {}

    @staticmethod
    def _safe_parse_json(raw: str) -> Dict[str, Any]:
        clean = raw.strip()

        if clean.startswith("```"):
            lines = clean.split("\n")
            clean = "\n".join(lines[1:])
            if clean.startswith("json"):
                clean = clean[4:]
        if clean.endswith("```"):
            clean = clean[: clean.rfind("```")]
        clean = clean.strip()

        try:
            return json.loads(clean)
        except json.JSONDecodeError:
            pass
        recovered: Dict[str, Any] = {}

        for key in ("sensitive_fields", "violations", "potential_attacks"):
            pattern = rf'"{key}"\s*:\s*(\[.*?\])'
            match = _re.search(pattern, clean, _re.DOTALL)
            if match:
                try:
                    recovered[key] = json.loads(match.group(1))
                except json.JSONDecodeError:
                    
                    objects = _re.findall(r'\{[^{}]*\}', match.group(1), _re.DOTALL)
                    parsed_objs = []
                    for obj in objects:
                        try:
                            parsed_objs.append(json.loads(obj))
                        except json.JSONDecodeError:
                            pass
                    if parsed_objs:
                        recovered[key] = parsed_objs

        for key in ("summary", "risk_level"):
            match = _re.search(rf'"{key}"\s*:\s*"([^"]*)"', clean)
            if match:
                recovered[key] = match.group(1)

        if recovered:
            print(f"[LLMAuditor] JSON truncation recovery salvaged keys: {list(recovered.keys())}")
        else:
            print(f"[LLMAuditor] Could not parse or recover JSON. Raw:\n{raw[:300]}")

        return recovered

    def _parse_sensitive_fields(self, raw_list: list) -> List[SensitiveField]:
        result = []
        for i, item in enumerate(raw_list):
            if not isinstance(item, dict):
                continue
            try:
                result.append(SensitiveField(**item))
            except Exception as e:
                print(f"[LLMAuditor] Bad sensitive_field[{i}]: {e} | {item}")
        return result

    def _parse_violations(self, raw_list: list) -> List[Violation]:
        result = []
        for i, item in enumerate(raw_list):
            if not isinstance(item, dict):
                continue
            try:
                item.setdefault("regulation", "General Data Privacy")
                item.setdefault("clause", "General Principle")
                item.setdefault("fields", [])
                result.append(Violation(**item))
            except Exception as e:
                print(f"[LLMAuditor] Bad violation[{i}]: {e} | {item}")
        return result

    def _parse_attacks(self, raw_list: list) -> List[PotentialAttack]:
        result = []
        for i, item in enumerate(raw_list):
            if not isinstance(item, dict):
                continue
            try:
                # affected_fields must be a list cause LLM sometimes returns a plain string
                af = item.get("affected_fields", [])
                if isinstance(af, str):
                    item["affected_fields"] = [s.strip() for s in af.split(",") if s.strip()]
                item.setdefault("affected_fields", [])
                item.setdefault("risk_factors", "")
                result.append(PotentialAttack(**item))
            except Exception as e:
                print(f"[LLMAuditor] Bad attack[{i}]: {e} | {item}")
        return result

    @staticmethod
    def _normalise_risk_level(raw: str) -> str:
        mapping = {
            "critical": "Critical",
            "high":     "High",
            "medium":   "Medium",
            "moderate": "Medium",
            "low":      "Low",
        }
        return mapping.get(raw.strip().lower(), raw.strip() or "Unknown")

    @staticmethod
    def _regulation_extra(reg_upper: str) -> str:
        if "HIPAA" in reg_upper:
            return (
                "HIPAA MODE: Identify all 18 Safe Harbor identifiers — names, dates (except year), "
                "geographic data below state, phone, fax, email, SSN, medical record numbers, "
                "health plan numbers, account numbers, license numbers, VINs, device IDs, "
                "URLs, IPs, biometrics, photos, unique codes.\n"
            )
        if "GDPR" in reg_upper:
            return (
                "GDPR MODE: Apply Article 4 — flag all data relating to an identifiable person. "
                "Flag Article 9 special categories: health, biometric, genetic, racial/ethnic, "
                "political, religious, sexual orientation data.\n"
            )
        if "PCI" in reg_upper or "DSS" in reg_upper:
            return (
                "PCI-DSS MODE: Flag PANs, CVVs, PINs, cardholder names, expiry dates, service codes. "
                "Distinguish SAD from CHD.\n"
            )
        return ""

    @staticmethod
    def _baseline_context(regulation_target: str) -> str:
        reg = regulation_target.upper()
        if "HIPAA" in reg:
            return (
                "HIPAA Privacy Rule (45 CFR §164.514): PHI includes 18 Safe Harbor identifiers. "
                "HIPAA Security Rule (45 CFR §164.312): Technical safeguards required for ePHI — "
                "access controls, audit controls, integrity controls, transmission security. "
                "HIPAA Minimum Necessary Rule (45 CFR §164.502(b)): Disclose only minimum PHI needed."
            )
        if "GDPR" in reg:
            return (
                "GDPR Article 4: Personal data = any info relating to an identifiable person. "
                "GDPR Article 9: Special categories (health, biometric, genetic, racial/ethnic, "
                "political, religious, sexual orientation) require explicit consent. "
                "GDPR Article 5: Data minimisation, purpose limitation, storage limitation. "
                "GDPR Article 83: Fines up to €20M or 4% global turnover for violations."
            )
        if "PCI" in reg or "DSS" in reg:
            return (
                "PCI-DSS Req 3: Protect stored cardholder data; never store CVV post-auth. "
                "PCI-DSS Req 4: Encrypt cardholder data in transit (TLS 1.2+). "
                "PCI-DSS Req 7: Restrict access on need-to-know basis. "
                "PCI-DSS Req 10: Log and monitor all access to cardholder data."
            )
        return (
            "General Privacy Principles: "
            "Names, emails, phones, SSNs, DOBs, addresses, IPs, passport numbers are Direct PII "
            "requiring pseudonymisation or encryption (General Principle 1 — Lawful Basis; "
            "General Principle 2 — Security Safeguards). "
            "Medical diagnoses, medications, doctor names, visit dates are PHI — protected under "
            "HIPAA and GDPR Article 9. "
            "Age, gender, zip code, occupation are quasi-identifiers — combination creates "
            "k-anonymity risk (General Principle 3 — Data Minimisation). "
            "Absence of access controls or audit trails violates General Principle 4 — Accountability."
        )

    def _merge_prescan_findings(
        self,
        report: AuditReport,
        high_risk: Dict[str, "ColumnProfile"],
    ) -> AuditReport:

        existing = {f.field for f in report.sensitive_fields}

        for col, profile in high_risk.items():
            if col in existing:
                for sf in report.sensitive_fields:
                    if sf.field == col and profile.pii_flags:
                        sf.confidence_score = 100
                        sf.detected_by = "merged"
            else:
                all_flags  = profile.pii_flags + profile.name_flags
                is_direct  = bool(profile.pii_flags)
                report.sensitive_fields.append(
                    SensitiveField(
                        field=col,
                        classification="Direct PII" if is_direct else "Quasi-Identifier",
                        recommended_action=(
                            "Pseudonymise / encrypt at rest — regex confirmed PII in sample values"
                            if is_direct else
                            "Review for quasi-identifier combination risk (k-anonymity)"
                        ),
                        reason="; ".join(all_flags),
                        confidence_score=100 if is_direct else 80,
                        detected_by="regex" if is_direct else "name_heuristic",
                    )
                )

        return report

    @staticmethod
    def _empty_report_dict() -> Dict[str, Any]:
        return {
            "summary": "Analysis failed — LLM did not return a valid response.",
            "risk_level": "Unknown",
            "sensitive_fields": [],
            "violations": [],
            "potential_attacks": [],
        }