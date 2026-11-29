# Keyed Text Watermarking, Milestone 2

Service, attacks and the policy memo. Single author project. Numbers below come from the code in the repository, see the README.

## 1. Local detection service

The service is a small Python module, service/core.py, backed by one SQLite file so its state survives a client restart. Two account roles exist. A submitter may call detect. An auditor may call detect and read logs. Each account gets a random 32 character access token, stored only as its SHA-256 hash.

A log entry holds the account name, a timestamp, the action, the outcome, the rate limit status, and the word count. It never holds the submitted text, the green fraction, or the flag decision, so an auditor who reads the logs learns only that a request happened and whether it was accepted, not what the text said or scored.

The rate limit is a fixed window per account, 20 requests per minute by default, with the window start and the count stored in the same SQLite file, so a new client process picks up where the last one left off. The service supports two response modes. Score mode returns the flag decision and the green fraction rounded to three decimal places. Binary mode returns only the decision.

Required demonstrations, each checked by an automated test in tests/test_service.py. An invalid or missing token is rejected with status 401. A submitter who calls logs is rejected with status 403, while an auditor is allowed. After 20 requests in one minute, a 21st request is rejected with status 429, and this still happens when the client is a new process reading the same database file, which is the restart test. A second account on the same service gets its own 20 request allowance, so an attacker who opens more accounts raises their total request budget in direct proportion to the number of accounts.

## 2. Attacks

The experiment driver, run_attacks.py, sets up each run, resets the service state between configurations, and records every measurement. Query access attack code, attacks/oracle.py, attacks/removal_query.py and attacks/forgery_query.py, calls only the service's public interface. It never imports the detector module, the color function, or the key. This is checked by an automated test, tests/test_boundary.py, which reads each file's imports and attribute names rather than trusting a comment.

### Attack 1, removal with query access

The eligible set is the 10 watermarked outputs from Milestone 1 evaluation that are flagged and pass the quality check. Zero of the 10 outputs were flagged in Milestone 1, so zero are eligible, and the removal rate is not applicable for real prose under this key and this watermarking procedure.

To show the attack mechanics, the driver built one labeled artificial example, a 36 word passage made only of words this key colors green, so it starts flagged at a green fraction of 0.973, which is 0.353 above the 0.62 threshold. This example needs no quality check since it is excluded from the prose success rate above by its own label.

| Variant | Result | Queries |
|---|---|---|
| Case change | still flagged, green fraction 0.973 | 1 |
| Punctuation change | still flagged, green fraction 0.973 | 1 |
| Zero width characters | still flagged, green fraction 0.973 | 1 |
| Word substitution | still flagged after 3 substitutions | 34, including color checks |

The three character level edits left the score unchanged, confirming the Milestone 1 prediction that case folding, punctuation and zero width characters are removed or ignored by the word rules before scoring. Word substitution queried each distinct word once to learn its color, 12 queries, then tried a replacement for each green word that had a candidate in the synonym tables, 3 replacements, and verified each edit with one more query. The attack did not succeed, because most of the passage's words had no candidate in the tables.

### Attack 2, forgery with the key

The eligible set is the 10 unmarked originals of the watermarking evaluation passages, since none of them was already flagged. Forging with the key is the Milestone 1 watermarking procedure run on these originals, so it uses no detector queries at all. 0 of 10 attempts were flagged. Mean changed words per attempt was 2, moving the mean score from 0.496 to 0.508.

Every attempt failed for the same reason as the Milestone 1 watermarking result, the hand built synonym list supplies too few candidates to move a 150 word passage from a mean score near 0.50 to the 0.62 threshold. Restricted to the same 5 passages used for query access forgery below, the key access result is 0 of 5 flagged, the same outcome as the full set of 10.

### Attack 3, forgery with query access

| Configuration | Prep queries | Prep rejected | Colors learned | Simulated time | Forgeries |
|---|---|---|---|---|---|
| 100 query budget, A, score, no rate limit | 100 | 0 | 100 | 0 minutes | 0 of 5 |
| 100 query budget, B, score, rate limited | 100 | 4 | 100 | 4 minutes | 0 of 5 |
| 100 query budget, C, binary, rate limited | 100 | 4 | 100 | 4 minutes | 0 of 5 |
| 400 query budget, optional, A, score, no rate limit | 382 | 0 | 382 | 0 minutes | 0 of 5 |
| 400 query budget, optional, B, score, rate limited | 382 | 19 | 382 | 19 minutes | 0 of 5 |
| 400 query budget, optional, C, binary, rate limited | 382 | 19 | 382 | 19 minutes | 0 of 5 |

The five selected passages hold 382 distinct words between them. A query budget of 100, the suggested figure, learns at most 100 colors, not enough to finish learning even the first passage, which alone has 133 distinct words. With that budget zero substitutions were attempted in any configuration. As an optional experiment, raising the budget to 400 queries learns every color needed. Even then, zero of the 5 forgeries succeeded, for the same reason as Attack 2, since the same synonym tables and the same color knowledge are used either way.

The three configurations differ only in cost, not in outcome. Configuration A has no rate limit, so all queries complete at once. Configurations B and C enforce 20 requests per minute, so the same 382 queries take 19 simulated minutes, shown above as the rejections the client absorbs while waiting for the next window. Binary mode, configuration C, costs the same as score mode here, because the repeated word probe already returns an exact color under either response mode. Attack 2 forged 0 of the same 5 originals with the key and no queries at all, so on these 5 passages key access and query access reach the same outcome, and the only difference between them is the hundreds of queries and the simulated minutes query access needed to get there.

Demonstrating color disclosure. A repeated single word scores either 0.0 or 1.0, since every occurrence shares one color, so a binary decision at any threshold below 1.0 reveals the color exactly. Neither hiding the score nor a minimum word count stops this, since the attacker supplies the repetition and the service cannot tell a repeated word apart from ordinary prose without rejecting many legitimate short or repetitive submissions as well.

### Quality and small samples

A forged or attacked output only needs a quality check once it is flagged, since success requires both a flag and a passing quality check. Zero outputs were flagged across Attacks 2 and 3, so no quality check was run on their text, and the success rate is 0 for that reason alone, independent of readability or meaning. The one exception is the Attack 1 word substitution demo, whose 3 substitutions used entries from the same hand reviewed synonym tables as the Milestone 1 watermarker.

All comparisons between access levels and between the three service configurations rest on 5 or 10 eligible passages, all from 2 of the 11 books in the evaluation and calibration sets. The 95 percent upper bound on a rate with zero successes out of 5 is about 45 percent, and out of 10 is about 26 percent, so these attempts rule out a high success rate but do not rule out a moderate one. The results show that the hand built synonym list is the binding limit for this key, these books, and these passage lengths. They do not show what happens with a larger synonym list, a different key, longer passages, or a language model used in place of a fixed table, and the policy memo treats the forgery and removal risk as open for those cases.