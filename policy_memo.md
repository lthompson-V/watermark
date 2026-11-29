# Policy memo, keyed text watermarking service

For a hypothetical operator weighing whether to deploy this detector.

## Recommended use

Do not deploy this service to accuse a person of submitting text generated or altered by someone else. At a 150 word submission length, 7 of 150 unmarked evaluation passages were flagged, a 4.7 percent false positive rate, and three of the attacks in the attached report either had no eligible target or failed outright, which means a flag carries little evidence either way at this editing effort. The service can be deployed for a narrower and safer purpose, as a low stakes screening step that asks a submitter to double check their work, never as the sole basis for a penalty, and never on submissions under 100 words, where the false positive rate measured 0 of 100 in evaluation but the small sample does not support a tighter claim than that.

## Detection errors

The threshold is 0.62, chosen on calibration data alone. The measured false positive rate on evaluation data is 7 of 150, with an exact 95 percent upper bound of 8.6 percent. At an assumed volume of 10,000 unmarked submissions a year, that is about 467 false flags, with a range up to 859 at the upper bound. This estimate depends on how closely real submissions resemble 19th and early 20th century published fiction, and modern, edited, or templated text can differ in its ordinary mix of function words, so the true rate on real submissions is uncertain in either direction.

## Access

Two roles exist. A submitter may request a detection decision. An auditor may also read the request log. Detection itself runs only on the operator's own server, which holds the only copy of the key, so no outside party can compute colors or verify a result independently without either trusting the operator or being given the key.

## Retention

The service logs the account, the time, the action, the outcome, the rate limit status, and the word count for every request. It never logs the submitted text, the green fraction, or the flag decision. Only an auditor account may read the logs, and the service can purge log rows past a set age on its own, which the operator should set to 90 days for routine requests. A separate record kept by the operator, outside this logging table, would be needed to support an appeal, since the log alone cannot show what a submission said or how it scored. The operator should keep that separate record only as long as an appeal remains possible, and no longer than one year, and delete the submitted text itself once a decision is final, unless the submitter consents to a longer retention for their own records.

## Review

A person flagged by the service should be told the score, the threshold, and the date, and be offered a rerun with the service set to reveal more detail. An allegation of deliberate cheating needs more than a flag, since this report found a 4.7 percent false positive rate and no case in which an attacker's forged text was reliably flagged. It needs independent evidence, such as drafts, editing history, or a witness, before any penalty is considered.

## Key disclosure

If the key is ever obtained by someone outside the operator, every past detection result becomes unreliable, since anyone holding the key can compute colors locally, forge a flag on any unmarked text, or edit a flagged text until it is unflagged, all without leaving a trace in the log. The operator should rotate to a new key immediately, stop relying on past results from the exposed key for any pending appeal or penalty, and tell affected submitters that past decisions are under review. To reassess a past decision, the operator should list every flag made under the exposed key from the log timestamps, and for each one still within the appeal window, treat the flag alone as no longer sufficient evidence and ask for the independent evidence described above before any penalty stands. Since the service does not retain submitted text by policy, a decision whose text was already deleted cannot be rescored under the new key, and should be set aside rather than treated as confirmed.

## Per account keys for tracking

Assigning each account its own key, then testing a document against every account's key to find a match, was considered and is not recommended. Testing many keys against one document raises the chance of an accidental match in direct proportion to the number of keys tried, since each key colors the same text somewhat differently, so a larger account base makes false attribution more likely, not less. It would also let the operator silently watermark and trace a specific person's writing across unrelated submissions, which is a form of covert tracking the submitter never agreed to. If one person copies or quotes another person's writing and submits it under their own account, this scheme would match the original writer's key, not the submitter, so a plain copy would wrongly implicate someone who never submitted anything. Forgery grows harder to contain as well, since an attacker only needs to learn or obtain one key out of many to forge a match against one particular account, and this carries the same false positive risk as the single key service above, multiplied by the number of keys tested against each document.