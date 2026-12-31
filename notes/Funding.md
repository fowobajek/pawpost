# Would the shelter be better off?

PawPost should earn a place in an adoption follow-up only if it leaves more for care than the same message with a simple gift request. The family has a reason to send an update. A stamp and matching phone wallpaper give the donor a digital keepsake. The card stays free, including after a decline. There is no physical fulfilment or obligation to share. Both shelters and all payments are fictional.

## Who pays and how they arrive

A shelter could offer a link in its existing adoption handover or an anniversary email sent with consent. A family makes a card for a foster carer. The family can give once, or send only the card. The recipient can opt to make a separate card using a cause-only invitation. A link contains no pet photo, message, amount, order ID, referral identifier or donor details. PawPost neither imports contacts nor automates outreach. No ad spend or virality is assumed.

[Charity e-cards](https://www.dontsendmeacard.com/how-it-works.html) illustrate an existing occasion. The [SPCA Selangor form](https://www.spca.org.my/donation-form/) lists RM30, RM50 and RM100 among its options. These examples inform the product concept. They supply no evidence of PawPost demand, retention or giving rates. Neither is a partner.

## For every 1,000 active users per month

Use one successful domestic consumer FPX gift per converting visitor. [Billplz Basic pricing](https://main.billplz.com/pricing) lists RM1.25 per transaction, with no annual Basic subscription. Its [fee guide](https://support.billplz.com/guide/pricing) applies 8% SST to the fee. Budget RM1.35 per successful gift in integer sen. PawPost takes RM0. Verify an eligible shelter's actual invoice, merchant approval, payment method and treatment of the digital thank-you before a pilot. These assumptions exclude cards, international and business transfers.

| Example gift | Processing incl. SST | Economic net to shelter | Net as share of gift | Gifts covering RM45 |
|---|---:|---:|---:|---:|
| RM10 | RM1.35 | RM8.65 | 86.5% | 6 |
| RM20 | RM1.35 | RM18.65 | 93.25% | 3 |
| RM35 | RM1.35 | RM33.65 | 96.1% | 2 |
| RM50 | RM1.35 | RM48.65 | 97.3% | 1 |

**Economic net differs from bank deposits.** Fees consume the organization's prepaid credit. A low balance may trigger a [reload in RM100 increments](https://support.billplz.com/guide/automatic-credit-reload) out of collections. Reconcile the bank, credit movements and original bills separately. Avoid counting a reload again as an expense. Budget a starting credit balance and liquidity for reversals. In a low-volume month, cash available immediately for care can be below economic net.

| RM20 gifts | Gross | Fees | Refunds | Shelter net | After RM20 support | After support and RM25 fallback |
|---|---:|---:|---:|---:|---:|---:|
| 0 | RM0 | RM0 | RM0 | RM0 | −RM20 | −RM45 |
| 2 | RM40 | RM2.70 | RM0 | RM37.30 | RM17.30 | −RM7.70 |
| 10 | RM200 | RM13.50 | RM0 | RM186.50 | RM166.50 | RM141.50 |
| 10 with a refund | RM200 | RM13.50 | RM20 | RM166.50 | RM146.50 | RM121.50 |
| 30 | RM600 | RM40.50 | RM0 | RM559.50 | RM539.50 | RM514.50 |

Assume a full refund leaves the original fee and no additional outgoing fee. A real disbursement can incur an extra charge. Subtract that fee, disputes, failed settlement losses, hosting, support, actual onboarding and any acquisition costs before claiming an incremental gain. No payment or shelter account has been connected. [Illustrative scenarios](../evidence/costs.csv) agree with a separate transaction simulation including duplicate confirmations.

### What if the two accounts add up but one shelter is short?

Open [Check a settlement](https://fowobajek.github.io/pawpost/#settlement). These are invented statements for one closed batch. Ten people gave RM20 in the example. Assume an RM100 transfer from Kopi House collections into its own prepaid balance. The example does not predict when a provider will reload.

| No refunds | Gifts | Credit at start | Top-up | Fees | Credit at end | Bank deposit | Economic net |
|---|---:|---:|---:|---:|---:|---:|---:|
| Kopi House | RM120 | RM10 | RM100 | RM8.10 | RM101.90 | RM20 | RM111.90 |
| Bunga Haven | RM80 | RM120 | RM0 | RM5.40 | RM114.60 | RM80 | RM74.60 |
| Both | RM200 | RM130 | RM100 | RM13.50 | RM216.50 | RM100 | RM186.50 |

Only RM100 arrives in the two banks now. Another RM86.50 remains as an increase in prepaid credit. For each shelter, match the bank movement to gifts less refunds and top-ups. Then compare closing credit with opening credit plus top-ups less fees. A bank shortfall cannot be offset by extra credit, or by another shelter receiving too much.

- **RM1 misrouted** changes the deposits to RM19 and RM81. The pooled total would pass. Both individual accounts fail.
- **RM1 missing** leaves the bank amounts intact and changes Bunga Haven’s closing credit to RM113.60. The credit check catches it.
- Toggle **Include one full refund** for a RM20 reversal at Bunga Haven. With otherwise correct records, the deposits total RM80 and economic net falls to RM166.50. Both checks can still pass.

The browser and [local ledger](../settlement/close.py) independently calculate [all six results](../evidence/settlement.json) in integer sen. The ledger replays each confirmation twice and refuses to mark a batch as reconciled if a refund precedes an unresolved payment. This is a training exercise. It has no access to bank records and does not control payouts. In a pilot, pause new requests on any unexplained difference. Continue processing pending events and refunds. Obtain independent provider and bank statements, check cutoff dates, reconcile bill IDs, credits, deposits and reversals, and document who authorized reopening.

### How fragile is a positive month?

Assume 1,000 independent people, each equally likely to make one RM20 gift, no refunds and RM25 infrastructure reserve. At an illustrative RM40 per hour of support, model the count using a binomial distribution. The probability of a loss is the probability of falling short of the required gift count. These figures describe assumptions, not a forecast or sampling intervals for actual demand.

| Monthly support | Fixed cost | Gifts to cover | Mean funds left at 1% | Loss probability at 1% | Giving rate for 95% chance of coverage |
|---|---:|---:|---:|---:|---:|
| 30 minutes | RM45 | 3 | RM141.50 | 0.27% | 0.63% |
| 2 hours | RM105 | 6 | RM81.50 | 6.61% | 1.05% |
| 4 hours | RM185 | 10 | RM1.50 | 45.73% | 1.57% |

At 0.2% giving with 30 minutes of support, the modeled loss probability reaches **67.7%**. In the [monthly budget](https://fowobajek.github.io/pawpost/#budget), open **Change support and hosting costs** to test a different workload. For a positive donor count without refunds, it also shows the modeled chance of a loss if that count were the monthly average. Seasonal, clustered or repeat use could materially change the tails. Measure actual staff time. [Recompute](../analysis/viability.py) the [72 scenarios](../evidence/viability.csv) with `python analysis/viability.py`. The notebook independently calculates [nine RM20 scenarios](../evidence/support.csv) with RM25 in reserve. The package checks each one against the larger grid. These are planning calculations using no training data.

### What would the same visitors have given anyway?

For a cautious comparison, give the existing direct appeal the same average gift and fee, no new overhead and no refunds. Ten RM20 gifts via PawPost leave RM141.50 after the full RM45 allowance. Seven direct gifts would leave RM130.55. Eight would leave RM149.20. The incremental results are **+RM10.95** and **−RM7.70**. At eight direct gifts PawPost would need at least eleven, or twelve if one is fully refunded. Users can test these assumptions in **How it works → Try the monthly budget → Would a direct appeal raise more?** The [5,208 comparisons](../evidence/direct.csv) cover the selectable cases, including three amounts of staff time and two hosting allowances. Only a randomized comparison can measure displacement.

The [eight direct-appeal cases](../evidence/appeal.csv) are checked against the separate grid above. A zero difference is a tie. Below zero, a direct request would leave more for care.

## Cost of serving the product

The released JSON contains 4,294,660 bytes. The entire static application including both sample rolls and local fonts totals 5,165,950 bytes before transfer compression. Fetching every runtime asset with gzip negotiation transferred 3,959,105 bytes of body data. Browsers, compression and caching can change actual usage.

- **Static demonstration**. Around 4 GB for 1,000 full downloads or 5.17 GB uncompressed fits within the [GitHub Pages soft bandwidth limit](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits). The demo uses a free public project site and performs model inference in the browser. The site has no payment processor, dynamic backend or production fundraising role. Network costs for visitors depend on their plan. 
- **Possible pilot**. A real gift flow needs approved hosting, a separate billing service, event verification, monitoring, privacy review and active staff support. Obtain quotes and confirm approval before starting a pilot. The prototype cannot establish what those services would cost.
- **Allowance and stop rule.** RM25 is an assumed contingency, not a quote. If approvals, quotas, error or expense limits are in doubt, keep the free editor available and disable new gifts. Continue to accept and reconcile verified pending events. Training, creative assets, engineering, legal review, domain registration, translation, dispute handling and setup are separate project costs. Recheck all prices at deployment.

## Payment and abuse controls

1. Verify the shelter's identity, authority, permitted fundraiser, destination and ownership of its own processor account. Require independent confirmation for any payout change. Show the approved name, purpose, fee and refund contact before payment. [Billplz describes donation links](https://support.billplz.com/guide/payment-link). A live integration would create a unique hosted bill for each attempt, with credentials held only on the server. Confirm the provider accepts this specific flow.
2. Allow only known recipients, MYR and the four amount choices. Rate-limit new orders by short-lived session and network plus a global budget. Challenge abnormal traffic, expire abandoned bills and alert on bursts. The local example enforces eight new orders per actor and 120 overall per rolling minute. Real limits require measurement. Client controls alone can be bypassed.
3. Treat redirects and success screens as untrusted. Verify the provider's [actual callback signature and fields](https://support.billplz.com/api) server-side and resolve uncertain payment state against the provider. Keep unique bill, event and payment keys. Never pay out on a click, a share, a browser message or a screenshot. Rewards have no cash value. A locally rendered digital stamp can be copied.
4. Reconcile each settlement against the provider, credit balance and bank. Hold out-of-order reversals and conflicting events for review. Reverse net totals and entitlements after refunds. A downloaded image cannot be recalled. No tax receipt is created by PawPost.
5. The [reference ledger](../settlement/ledger.py) runs offline on fictional events. Its test signature format is intentionally independent of the provider. There is no vendor callback handler or live merchant setup. Keep authentication, access logs, retention, support, consent, incident response and key rotation under a separately reviewed operating plan.

Sources checked on 31 December 2026. Recheck provider terms, fees and quotas before a real pilot.
