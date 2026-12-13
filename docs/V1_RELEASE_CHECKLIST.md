# v1.0 release readiness

Development baseline: released v0.9.0, commit a77f4f5.
No changes to the existing production database are required for this candidate.

- [ ] Review the candidate diff; confirm no previous feature is removed.
- [ ] Install the exact dependency lock in a clean Python 3.12 environment.
- [ ] Run all previous regression tests plus guest/no-credentials headless UI,
  human approval, identity reset and task/artwork scope coverage.
- [ ] Run the fresh schema and existing artwork migration on disposable
  PostgreSQL; verify SQL checks for two identities and anonymous denial.
- [ ] Open a review branch and confirm both GitHub Actions jobs pass.
- [ ] Review dependencies and security advisories; do not claim a full audit.
- [ ] Test a new local guest session, manual work, CSV import/export,
  classifier, assignment, reporting, artwork, deadlines and all five assistant modes.
- [ ] After deployment approval, test login, persistence, two distinct accounts,
  RLS and account switching on the existing live app. Use fictional test records.
- [ ] Confirm the guest experience and human approval gates on the live host.
- [ ] Review mobile and desktop layout, visible labels and navigation.
- [ ] Only then publish v1.0 release notes, noting any limitations and actual
  test results. Do not invent usage metrics or claim universal security.

Rollback: retain v0.9.0 as the last verified release and revert the candidate
deployment if installation or regression checks fail. Do not run the fresh
schema on the existing database or change production policies without a
separate reviewed migration and explicit approval.
