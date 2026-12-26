---
summary: "Decision: policy can ask for a person. The call is refused, a person approves exactly that call, and it is then allowed once."
brief: >-
  The runtime decision can only allow or deny, and a standard gateway cannot hold a call open while a person
  thinks. The decision is to refuse the call with a request number and let the agent send the same call again
  after a person approved it. The approval is tied to a digest of the whole call and is used once. The approver
  signs in to the core, belongs to the agent's owner group and is never the person whose session it is. The
  approver sees only the argument fields that the policy names, and those values are deleted afterwards. Where a
  gateway does not say who started the agent, the approval counts and the evidence says that this was not
  checked. Accepted; not built.
audience: [author, audit]
depth: 3
component: agent-path
---

# 0016. A person approves one tool call

## Status

Accepted (implementation pending: nothing described here is in a release)

## Date

2026-12-26

## Context

`POST /access/v1/evaluation` answers allow or deny. A policy author who meets a risky but useful tool has to block it or
let it run. There is no route, table or record of the core's own for a person's answer to an agent. A gateway can report
`human.answer` through `POST /v1/records`, and all of it is the gateway's claim.

[0009](0009-foreign-enforcement-points.md) refuses a call that needs a person, because a standard gateway cannot wait. It
asks for a new record before that changes, one that keeps its decisions 1 to 8 for gateways that cannot wait.

Considered:

- **Hold the call open until a person answers.** Envoy ext_authz and AuthZEN clients give up after seconds, and a person
  takes minutes. Each waiting call would also hold a connection.
- **Let the gateway ask the person and report the name.** Then the approver is a claim, and the evidence cannot show that a
  person decided.
- **Approve a tool for a while, not a call.** Simple, and the agent can then do things the approver never saw.

## Decision

1. **Policy asks.** A policy bundle can hold a list of approval rules. They are read only when every other rule allows the
   call, so an approval never turns a deny into an allow.
2. **The call is refused at once, with a request number.** The answer is `decision: false` with the reason
   `approval-required`. Nothing is held open. A gateway that knows nothing of approvals sees an ordinary deny, so
   decisions 1 to 8 of 0009 stay true for every gateway.
3. **An approval is for one call.** The request is bound to a digest over the provider, the principal, the agent, the task
   where there is one, the tool, the digest of the arguments, and the approval rule. Any change to these is a new request.
4. **A person decides in the core,** with their own sign-in or through a configured delegate, as for a change. The approver
   is in the `owner` group of the agent's definition. The person whose session it is cannot approve, and neither can
   automation. One approver is enough; the format leaves room for two.
5. **When it is not known who started the agent.** A standard gateway names the agent and nobody else. The approval then
   counts, and the record says that the approver could not be compared with that person.
6. **The approver sees the fields the policy names,** and the names of the fields that are not shown. The values are kept
   only until the request is used, denied or expired. The evidence chain never holds them; it holds a digest of what was
   shown.
7. **The approved call is allowed once.** The agent sends the same call again and the whole policy runs again, with the
   rules of that moment. Marking the approval used and writing the decision's record are one transaction. An approval that
   is not used in time expires.
8. **The core writes the evidence.** The request, the answer, the expiry and the use are records of the core's own, and
   `clearance verify` checks offline that they belong together.

To be carried out by: `schemas/policy.schema.json` and `internal/decide` (the rule), `internal/server` (the answer and the
routes), the store (the requests), `schemas/evidence.schema.json`, `contract/`, `extauthz/` (the number and the state in
its answer), and a page in clearance-ui.

## Consequences

- A policy author has a third answer, and it works with a gateway that was never written for it. The agent or its harness
  has to send the same call again; one that never does stays refused.
- The approver decides on what the policy author chose to show. A badly chosen list hides what matters, so the page names
  every hidden field.
- If the answer to the approved call is lost on the way, the approval is used and the call did not run. A person has to
  approve again. That is the safe direction.
- The core cannot see what a gateway does after an allow. For a foreign gateway the outcome stays not observed (0009,
  decision 7).
- For a few minutes to hours the database holds argument values that a policy author chose. Backups made in that time hold
  them too.
- New public surface, beta while 0.x ([0007](0007-semantic-versioning-while-0x.md)): the approval rules in a policy bundle, the
  routes to approve and deny, new reasons, and new record kinds.
