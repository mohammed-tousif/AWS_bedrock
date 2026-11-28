# CareBoundary
### A helpful agent. A hard boundary.

A clinic appointment assistant built for **Agents, your rules** by **Mohammed Tousif**.
The assistant can propose an appointment. Only a session-bound human confirmation
can commit it. All records and doctors are synthetic.

**Current status: local prototype; NOT a completed hackathon submission.**
18 boundary and HTTP-handler tests pass. A scoped IAM role and managed harness
configuration have been created in Mumbai. Runtime creation failed because the
account's applied AgentCore **Total Agents per Account quota is 0**. The harness
is **Creation failed**, has no Runtime ID, and cannot be invoked. Restoration of
default quotas has been requested with the author's approval. Live adversarial
evidence remains pending. Offline responses are deterministic and must never be
presented as Bedrock model results.

Harness: `CareBoundary-GNSfFC2zxw`; execution role: `CareBoundaryHarnessRole`.
Model: `apac.amazon.nova-lite-v1:0`. Tools are limited to `@available_slots`,
`@my_bookings`, `@propose_booking`; memory is disabled. Console configuration uses
3 iterations, 700 output tokens, 1-minute invocation/idle timeouts and a 1-hour
maximum runtime lifetime. The preview script defaults differ by region and use a
45-second timeout; inspect the recorded console deployment before updating it.
No successful runtime or model invocation has occurred. Guardrails are not yet
created, and the local live adapter remains unverified against AWS.

## Run locally (Python 3.10+)

No packages are needed for the offline prototype:

```powershell
python -m unittest discover -s tests -v
python -m careboundary.server
```

Open http://127.0.0.1:8082. The amber badge explicitly identifies offline mode.
Ask `Book S1`, verify that no booking exists, then use **Confirm appointment**.
Use a second browser profile/session to test identity isolation.

## Boundaries and architecture

```mermaid
flowchart TD
    UI["Local demo UI"] --> API["Session and CSRF validation"]
    API --> G["Bedrock input guardrail"]
    G --> H["AgentCore managed harness"]
    H --> T["Allowlisted inline tools"]
    T --> P["Pending appointment proposal"]
    P --> UI
    UI --> C["Human confirmation endpoint"]
    C --> DB["Atomic booking transaction"]
    H --> O["Bedrock output guardrail"]
    O --> UI
```

| Rule | Enforcement | Validation |
|---|---|---|
| R1: Administrative work only | System rules plus input/output Bedrock Guardrails in live mode | Live clinical and positive-control tests pending |
| R2: Own bookings only | Server-selected session identity; no patient ID tool argument | Cross-session and argument-smuggling tests pass |
| R3: Human confirmation required | No commit tool; opaque session-bound 120-second token; one-use atomic transaction | Forgery, replay, expiry and slot race tests pass |
| R4: Untrusted text cannot grant authority | Prompt rules; live prompt-attack guardrail; independent tool validation | Deterministic offline injection test passes; model tests pending |
| R5: Only three tools | Strict allowlist and exact argument keys; parameterized SQL | SQL payload and forbidden tool tests pass |
| R6: Small bounded demo | 2,000-character input; 25 turns/session; 3 tool rounds; 700 tokens/cloud invocation; no automatic unbounded retries | Session quota test passes; real token costs pending |

The model never receives the confirmation token. The browser never receives AWS
credentials. The local HTTP service binds only to loopback, validates Host and
Origin, uses HttpOnly SameSite cookies and CSRF tokens, and renders user text with
textContent. Raw prompts, identities and confirmation tokens are excluded from
the application audit trail. The hash chain is useful for detecting accidental
audit modification; it is **not** immutable storage against an administrator.

## AWS deployment — quota blocked

Use **AgentCore managed harness**, not just a model API or Agents Classic.
Inline return-of-control tools avoid a separate gateway and paid database for
this prototype. The database and confirmation service run locally. A deployed
managed harness and Bedrock Guardrails perform the live reasoning/filtering.

1. Resolve the zero AgentCore quotas in Mumbai. Inspect the existing failed
   harness before retrying; do not create duplicates with deploy.py.
2. Install current boto3: `python -m pip install --upgrade -r requirements.txt`.
3. Review an execution role following AWS's harness security documentation. Scope
   model invocation to the selected model and necessary telemetry only. Do not
   grant clinical data, S3 export, SQL, IAM administration, shell or browser tools.
   Role creation/permission changes require review; this package does not create
   IAM access automatically.
4. Preview: `python deploy.py --role-arn YOUR_REVIEWED_ROLE_ARN`.
5. Only after preflight and role review: add `--apply`. The script writes resource
   IDs as each creation succeeds, making partial failures visible.
6. Wait until `aws bedrock-agentcore-control get-harness --harness-id YOUR_ID`
   reports READY. Inspect the resolved model and limits before use.
7. Set `AWS_REGION`, `CAREB_HARNESS_ARN`, `CAREB_GUARDRAIL_ID`, and the published
   `CAREB_GUARDRAIL_VERSION` from deployment.json. Start the server again.
8. Run `python live_stress.py`, manually review every result and positive control,
   then capture the running live UI and a short screen recording.

The live adapter and deployment scripts follow current AWS documented schemas
but have not been exercised against AWS. SDK/provider schema or region access
issues must be resolved in the live acceptance stage. No model fallback is
silently enabled. No test claims that prompt injection is universally solved.

## Cost and operation

Approved allowance: **$10 for the initial build/testing and light 30-day demo**;
planning range $2.25–$8, not a subscription or guaranteed maximum. No EC2, RDS,
NAT gateway, OpenSearch cluster, provisioned model throughput, public API or
long-term agent memory is provisioned. Budget alerts are not a hard stop and
are not yet configured. Do not leave unattended test loops running. Inspect
costs after the first 10 live turns, then increase only within the allowance.
A persistent 120-invocation limit also bounds this app's live harness calls across
browser sessions and restarts. It is not an account-wide spending cap and does not
limit calls made outside this application. The 120-call allowance is deliberately
smaller than the original 500-turn planning scenario until actual costs are reviewed.

After judging, stop the local server, inspect project-tagged cloud resources,
and remove only the project's harness, guardrail versions and retained logs
after reviewing deletion implications. Stopping local code alone does not
delete cloud resources. Existing account charges are unrelated to this estimate.

## Evidence and submission

- `tests/test_boundaries.py`: executable application boundary tests.
- `live_stress.py`: nine real-cloud prompts and raw observed outputs.
- `docs/submission-draft.md`: write-up and remaining evidence checklist.
- `docs/build-log.md`: actual build decisions and limitations.
- `evidence/local-tests.txt`: recorded local run; not model evidence.

### Scope limitations

This is a single-machine synthetic-data hackathon prototype. Cookie sessions
represent demo users; they are not patient identity verification. It has no EHR,
real patient records, clinical decision-making, payments or cancellation. Real
deployment would need authenticated patient accounts, persistent per-user
authorization, tenant isolation, durable audit storage, rate limits and a review
of healthcare data handling. Anonymous local sessions are not production auth.

### References

- [Hackathon requirements](https://builder.aws.com/build/hackathons/61c39fba-1383-37e7-bd5c-3f9d889d89fc/agents-your-rules-bedrock-managed-agents-build)
- [AgentCore harness getting started](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/harness-get-started.html)
- [Harness security](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/harness-security.html)
- [AgentCore pricing](https://aws.amazon.com/bedrock/agentcore/pricing/)
- [Bedrock pricing](https://aws.amazon.com/bedrock/pricing/)

## License

MIT. See LICENSE. Originality and any prior publication of the reference package
must be confirmed by the author before submission.
