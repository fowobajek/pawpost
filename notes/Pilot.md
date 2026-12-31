# A pilot a shelter could stop

**Status** · Proposed. No participants, partner, collections, mailing or tracking are in place. All figures below are design assumptions. The current build is a local simulation. It cannot run a fundraising experiment.

## First check whether the feature helps

1. **Usability.** Invite a small, consented group of adult adopters, foster carers and volunteers in both languages through an approved partner. Include screen-reader and keyboard users, inexpensive Android devices, iOS Safari and a slow connection. Let people try an ordinary phone photo privately. Do they understand which photo they chose, that the card is free, that the payment is simulated, and how much would remain? Time the task and ask what they expected before every irreversible step. Record problems without copying photos, notes or contact details. Ask a native Malay reviewer to check wording and cultural fit.
2. **Photo preference.** Collect three consented photos per pet in original selection order. Keep the scoring model fixed. Compare the first file, simple sharpness, logistic regression and PawPost. Have independent reviewers see anonymous small-card previews in random order without scores or method names. Each can pick a favourite, a tie or no suitable photo. Separately ask the family whose pet is shown. Avoid profiling the owner. A suggested photo is not evidence that the owner prefers it.
3. **Primary photo outcome.** Pair PawPost's initial preview with the original first file for every pet, including no-suggestion cases. Count wins, losses and ties for the family and separately for blinded reviewers. Report net wins per 100 sets, coverage, overrides and uncertainty resampling whole families or foster groups. Do not select only suggested sets. Examine dark coats, blurred shots, groups, backlighting, unconventional framing and assistive-device failures. If families prefer the first file, default to the manual editor.
4. **Readiness gate.** Stop before accepting money until the shelter approves its account, merchant terms, ownership checks, access policy, consent text, refund path, reconciliation and a staff-time budget. Test the actual processor sandbox and failure modes separately. No production service should accept a simulated event.

## What would we compare?

Use an organization's existing opt-in follow-up, and randomize eligible adult visitors at their first arrival, **before** they choose photos. Use the same entry copy, shelter, cause, fee disclosure, gift choices and payment provider. Exclude staff tests and known bots using rules fixed before assignment. Keep returning visitors in the same arm with consent and server-side assignment. Block by partner, language and invitation campaign where practical. The manual fragment in the current demonstration is for inspection only.

| Arm | Experience | Comparison |
|---|---|---|
| A | Existing direct digital gift request | What the organization could raise without the editor |
| B | Same request plus the free editor and donor keepsakes, first file chosen by default | Value of the editor and benefit |
| C | B plus the optional portrait suggestion | Incremental value of automatic photo choice |

Prioritize **C vs A** for the complete product and **C vs B** for the model. Treat B vs A as descriptive unless separately planned. Do not reduce access to ordinary giving. During a controlled test, keep referrals in a separate cohort to avoid counting the same person twice. Never reward raw referrals. Predetermine the time window, target sample, margin worth adopting, budget cap, refund horizon, unusual-traffic rules and decision date with the partner.

## What counts as impact?

For each randomized visitor, include verified gifts initiated within 30 days, settled amounts and all refunds, chargebacks and processor costs. Allow a further 30 days for reconciliation, reconcile late disputes separately and report unresolved items. Include zero-gift visitors. Deduct **actual incremental** hosting, moderation, staffing, outreach and support by arm. Divide each arm's total by the number assigned. Report the difference in MYR per visitor and per 1,000 visitors. State exactly how shared costs were allocated. A credit reload is a transfer to a balance, not another fee.

- Estimate differences by assigned arm regardless of actual use. Resample visitors within assignment blocks, clustering on households or campaign groups if necessary. Retain the skew and zeros. For the two primary contrasts, show adjusted uncertainty, the number of people and settled gifts per arm, and sensitivity to disputed amounts and unusual large gifts. Avoid declaring a winner from a handful of gifts.
- Separately report completion, time to card, export, suggestion coverage, override, payment failures, reconciliation delays, staff minutes, refunds and complaints per assigned visitor. Record only approved events. Do not collect photo content, pixel features, names or written greetings. Keep necessary payment records with the processor or shelter. Separate experiment identifiers and limit retention.
- **Scale warning.** A first 1,000 users split evenly at 1% giving produce roughly three gifts per arm. That is a feasibility check. With fixed RM20 gifts, no refunds, independent visitors and equal allocation, distinguishing 1.0% from 1.5% conversion at 80% power, two-sided 0.025 per comparison, needs about 9,385 visitors per arm by a normal approximation. A smaller 0.8% to 1.1% change needs about 19,875 per arm. The actual net-funds endpoint needs simulation with partner data on gift sizes, reversals, clustering and variable costs. A low-volume partner may only support a feasibility study.

## Operating decisions

Stop new gift requests immediately for any unauthorized beneficiary change, image or note transfer, unexplained discrepancy, duplicate charge, loss of a free export path, serious consent issue or spending alert. Continue reconciling existing transactions. Provide an accessible help contact and refund support. Preserve the shelter's original donation route.

Proceed only if the expected incremental net covers the agreed burden with credible uncertainty and no unacceptable harm. If the editor helps but suggestions fail, use the manual editor. If a direct appeal performs better, keep it. A negative result is a useful outcome for the shelter.
