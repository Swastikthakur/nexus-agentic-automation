# Synthetic demonstrations
Create a workspace in the web UI, then open **Workflow builder** and select a demonstration.
- Customer support: C-101 duplicate payment high severity, C-102 delivery status. Acknowledge without promising a refund. An approval must precede the synthetic outbox record.
- Sales: L-101 Northstar qualifies (90), L-102 Elm (42) does not. Approve the synthetic follow-up.
- Invoice: I-101 differs from its purchase order by 250; I-102 matches. Approve a local review record, not payment.
- Onboarding: E-101 gets equipment, access request, training, manager check-in tasks. Approval creates a local task record, not real access.
- Reporting: revenue 100000, cost 63000, profit 37000; source IDs M-101 and M-102.
Reject any pending write and verify there is no synthetic effect. Each scenario is covered by an API/engine integration test.
