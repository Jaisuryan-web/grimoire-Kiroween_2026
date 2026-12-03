# GRIMOIRE verification rules
| id | lvl | field | condition | sev | message |
|----|-----|-------|-----------|-----|---------|
| SEC-001 | 2 | password_storage | in [plaintext,md5,sha1,none] (auth/login) | high | Use argon2/bcrypt |
| SEC-002 | 2 | secrets_in_code | == true | high | Secrets from env only |
| SEC-003 | 2 | rate_limited | false (auth/login/upload) | medium | Add rate limiting |
| ARC-001 | 2 | target | L1 rejected or contradicts accepted L1 | high | Contradicts design |
| ARC-002 | 2 | libraries,database | not in tech.md allow-list | medium | Not approved |
| REQ-001 | 3 | criteria | L0 without accepted L3 at end | medium | Requirement unverified |
| CON-001 | 2 | contradicts | 2 open hypotheses, same target | medium | Resolve conflict |
| TST-001 | 2 | test_criteria | empty | low | Add test criteria |
