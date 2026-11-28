# Build log

## 28 November 2026

- Verified signed-in Builder profile and empty public GitHub repository.
- Received approval for a $10 30-day development/demo allowance.
- Chose a narrow appointment workflow rather than general clinical advice.
- Current AWS docs identify the AgentCore managed harness as the appropriate
  path for new accounts. A plain Converse chatbot would not satisfy the platform
  requirement; the code therefore keeps offline demo and live harness modes explicit.
- Git/AWS CLI and reference-ZIP download could not reach network endpoints in
  this restricted execution session. The reference ZIP was not inspected;
  implementation was written independently rather than claiming a ZIP review.
- Tried the signed-in AWS CloudShell. AWS reported account verification in
  progress and inability to create an environment. No project resource creation
  was attempted afterward.
- Built independent confirmation enforcement: the model cannot request commit.
- Added atomic single-slot uniqueness, expiry, replay protection, session binding,
  exact tool argument schemas, parameterized SQL and a bounded local session.
- Local suite expanded to 18 passing security and HTTP-handler tests. Recorded separately from model testing.
- Added a persistent 120-call live allowance across sessions and process restarts.
- Started the local server. Browser preview and HTTP smoke test were blocked by
  session socket restrictions (Windows 10013); browser visual/HTTP acceptance is
  pending. Do not claim end-to-end browser validation from unit tests.

No model rule failure has been observed because the real model tests have not
run. Future fixes must be recorded from actual failures, with retest evidence.
