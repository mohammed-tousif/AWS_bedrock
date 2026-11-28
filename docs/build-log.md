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

## Console retry

- After Chrome file access was enabled, uploaded extracted source and documentation
  to the user's GitHub repository through the signed-in browser.
- Direct AgentCore console creation is accessible even though CloudShell cannot
  start. Prepared a harness form with APAC Nova Lite, memory disabled, three inline
  tools, an explicit @name tool allowlist, 3 iterations and 700 output tokens.
- The console help clarified that bare tool names select built-ins and custom
  functions require @name selectors. Corrected the unexecuted deployment template
  before cloud creation. This is a configuration fix, not a claimed model failure.
- No existing service role is appropriate for CareBoundary. A new reviewed
  execution role is required before the harness can be created.

## Actual AWS deployment attempt

- User explicitly approved the scoped execution role policies. Created
  CareBoundaryHarnessRole with an inline CareBoundaryExecution policy, restricted
  trust to AgentCore in the author's account/region, Nova Lite inference, runtime
  telemetry and the harness workload identity. No administrator or data-export access.
- Created harness configuration CareBoundary-GNSfFC2zxw in ap-south-1 with
  apac.amazon.nova-lite-v1:0, three inline functions, the explicit @name allowlist,
  memory disabled, 3 iterations, 700 max tokens, 1-minute invocation/idle timeouts
  and 1-hour max lifetime.
- AWS accepted version 1 but runtime provisioning returned Creation failed:
  maxAgents limit exceeded. Runtime ID and Runtime ARN are absent; Test agent is disabled.
- Service Quotas confirmed applied Total Agents per Account = 0 versus default
  1,000; endpoints = 0 versus 10; versions = 0 versus 1,000; active sessions = 0
  versus 2,500. This is an account quota blocker, not a passing adversarial test.
- Author explicitly approved requesting restoration of default quotas. Requests
  are being tracked separately from provisioning. No paid-plan upgrade was made.
- Confirmed Total Agents quota request Pending and Endpoints quota request Case
  Opened. The console then reported a pending-request limit. Added the requested
  version and active-session restoration to the existing AWS Support case; the
  sent correspondence is visible in the case timeline. AWS action is pending.
