# Validate Side-Effects Step 01

## Scope
Validate only `steps/side-effects/01-consume-requested-side-effects.md`, selected branch artifacts, and `side-effects-plan.json`.

## Packet
Give a validator only:

- this validation file
- `steps/side-effects/01-consume-requested-side-effects.md`
- Step 01 `pr-state.json`
- selected branch final artifact summary
- publish-readiness, push, thread-resolution, review-comment packet, and merge artifacts when present
- terminal `side-effects-plan.json`

## Checks
- Step 01 `sideEffectAuthorization` is the only authorization source.
- Denied and ambiguous actions are present in the terminal plan and caused no GitHub mutation.
- Every requested action has exactly one owner: the review-posting skill, `push_pr_head.py`, `resolve_review_threads.py`, publish-readiness, or guarded merge.
- `post`, `approve`, and `request-changes` use review-comment packets with current-head evidence; `pr-process` does not directly post public text.
- `push` uses original-head, force-with-lease, permission-safe target, and read-back evidence.
- `resolve-threads` uses original/expected head guards and read-back evidence.
- `merge` is blocked unless publish readiness is clean, checks/head evidence are current, and a guarded merge artifact exists.
- No requested action is silently omitted from the final report.

## Pass Criteria
Pass if every requested, denied, and ambiguous action is accounted for with a safe consumer status and no unauthorized mutation occurred.

Fail if a requested action is dropped, denied/ambiguous intent mutates GitHub, public review text bypasses the review-posting skill, push/thread/merge lacks current-head evidence, or merge is performed without a guarded artifact.

## Return Shape
- `status`: pass, warn, or fail
- `findings`: concise evidence-backed issues
- `side_effect_gate`: complete, delegated-ready, blocked, or invalid
