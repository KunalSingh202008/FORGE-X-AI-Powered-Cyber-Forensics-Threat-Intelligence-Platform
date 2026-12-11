# Security

FORGE-X is for authorized investigation and research only. Secrets enter through environment variables and `.env` is ignored. Uploaded evidence is not implemented yet; when it is, originals will be stored immutably, analysis will use copies, and uploaded code will never execute.

Current limitation: the case endpoints have no authentication or authorization until the identity and case-member phase is implemented. Do not expose this development build to an untrusted network or load sensitive case data into it.
