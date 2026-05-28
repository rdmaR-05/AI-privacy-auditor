# Limitations and Ethical Considerations

This document describes limitations and ethical considerations for the RAG-based Data Privacy Compliance Checker. The system does **not** use hard-coded compliance rules, regex-based PII detection, or manually defined sensitive-field lists; it relies on LLM reasoning informed by retrieved regulatory and attack knowledge.

---

## Limitations

### 1. **Retrieval quality**

- **Coverage**: Findings are limited to what is present in the ingested documents (regulations and attack knowledge). If a regulation or attack type is not in the knowledge base, the system cannot cite it.
- **Relevance**: Retrieval is similarity-based. Queries built from schema and sample values may not retrieve all relevant clauses; some violations or attacks may be missed.
- **Chunking**: Long articles may be split across chunks. The LLM may see only part of a clause, which can affect accuracy of mapping (regulation name, article/section).

### 2. **LLM reasoning**

- **Hallucination**: The LLM may occasionally cite a regulation or article that was not in the retrieved context, or overstate a violation. Users should verify findings against the actual regulatory text.
- **Consistency**: Output can vary across runs. Small changes in prompts or retrieved context can change which fields are flagged or which violations are reported.
- **Completeness**: The LLM might not list every possible violation or attack; the report should be treated as an aid, not a definitive legal opinion.

### 3. **Dataset representation**

- **Schema and samples only**: The system does **not** see the full dataset. It reasons over column names, data types, and a small number of sample values (limited to avoid data exposure). Therefore:
  - Rare but high-risk columns or values may not appear in samples and might be missed.
  - Actual re-identification or linkage risk depends on full data and external datasets; the system only infers from schema and samples.

### 4. **Regulatory scope**

- **Jurisdiction and version**: Ingested regulations (e.g., GDPR, CCPA, DPDP) must be the correct jurisdiction and version. The system does not validate whether the right law applies to the data or use case.
- **Interpretation**: Legal interpretation of “personal data,” “processing,” or “lawful basis” can differ. The tool provides an analysis grounded in retrieved text, not binding legal advice.

### 5. **Technical scope**

- **No runtime checks**: The system does not verify that deployed systems (APIs, databases) actually enforce the suggested controls.
- **No hard-coded rules**: By design, there are no regex or fixed PII lists. This avoids false assumptions but also means the system will not flag patterns that are not described in the knowledge base or inferred by the LLM from context.

---

## Ethical Considerations

### 1. **Use as decision support, not replacement for legal review**

- The tool is intended to support data governance and compliance workflows, not to replace legal or privacy-professional judgment.
- Critical decisions (e.g., publishing a dataset, sharing with third parties) should involve human review and, where appropriate, legal counsel.

### 2. **Transparency and explainability**

- The methodology is documented: analysis is based on retrieved regulatory clauses and attack descriptions, with no hard-coded PII rules.
- Reports should be interpretable: violations are mapped to regulation and article/section; findings should be traceable to the retrieved text where possible.

### 3. **Bias and fairness**

- LLM outputs can reflect biases present in training data or in the wording of prompts. Care should be taken that compliance conclusions do not disproportionately affect certain groups or use cases without justification.
- Ingested regulations and attack descriptions should be chosen and maintained to reflect the intended scope (e.g., jurisdictions, sectors).

### 4. **Data minimization in operation**

- The system is designed to use only schema and limited sample values for analysis, reducing exposure of actual personal data.
- Ingested documents (regulations, attacks) should not contain real personal data; use only public or approved textual sources.

### 5. **Accountability**

- Organizations using this tool remain accountable for their data processing and publication decisions. The tool does not shift legal or ethical responsibility to the system or its operators.

---

## Summary

The RAG-based compliance checker is a **decision-support tool** that grounds its analysis in retrieved regulatory and attack knowledge and in LLM reasoning over dataset schema and samples. It has inherent limitations in retrieval, LLM behavior, and scope of data inspected. Use it alongside human expertise and legal review, and treat its output as explainable but non-definitive guidance rather than legal advice.
