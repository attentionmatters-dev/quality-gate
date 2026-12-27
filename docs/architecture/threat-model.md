# Threat model

- **Purpose:** Threats to quality-gate, their risk and the mitigations in place, following the threat modeling standard of Attention Matters (STRIDE). Base model: <link to the fruehlux threat model | none>.
- **Status:** Draft | Current
- **Date:** YYYY-MM-DD (last change)

Headings and table columns follow the standard; do not change them.

## 1. What are we working on?

Short description of the system in two or three sentences. Which data needs protection (personal data, credentials, API keys)?

```mermaid
flowchart LR
  user([User]) -->|HTTPS| app[Application]
  subgraph cluster [Trust boundary: cluster]
    app --> db[(Database)]
  end
  app -->|API| ext[External service]
```

| ID | Element | Type | Trust boundary |
| --- | --- | --- | --- |
| F1 | User → application | Data flow | Internet → cluster |

## 2. What can go wrong?

| ID | Element | STRIDE | Threat | Risk | Reason |
| --- | --- | --- | --- | --- | --- |
| T1 | F1 | S | … | high / medium / low | … |

For LLM or agent features, also check the OWASP Top 10 for LLM Applications: prompt injection, sensitive data disclosure, excessive agency.

## 3. What are we doing about it?

| Threat | Decision | Mitigation | Evidence |
| --- | --- | --- | --- |
| T1 | mitigate / avoid / transfer / accept | … | test, CI check, configuration or alert (link) |

Open risks with a concrete attack path are tracked privately; here only: "T… — open risk, tracked privately". Known limits of a mitigation may be stated if they describe no attack path.

## 4. Did we do a good job?

- **Last review:** YYYY-MM-DD, reason: …
- **Pull requests** answer: "Does this change the threat model?"
