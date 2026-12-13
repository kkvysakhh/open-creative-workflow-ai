# v1.0 release readiness

Development baseline: released v0.9.0, commit a77f4f5. No changes to the existing production database were required for v1.0.

## Verified on 13 December 2026

- [x] Review the candidate diff; retain previous feature modules and approval controls.
- [x] Install the exact dependency lock in a clean Python 3.12 environment; dependency consistency check (`pip check`) passed.
- [x] Run the regression suite (159 Python tests), including guest/no-credentials headless UI, human approval, identity reset and storage scope coverage.
- [x] Run fresh schema and artwork migration on disposable PostgreSQL; verify SQL checks for two identities and anonymous denial.
- [x] Verify GitHub Actions on the review branches and main: Python 3.12, Python 3.14 and PostgreSQL RLS jobs passed. [Main CI evidence](https://github.com/kkvysakhh/open-creative-workflow-ai/actions/runs/49090539807).
- [x] Confirm live guest experience: 15 fictional demo tasks (5 completed); correct classification of a sample request; creation and assignment blocked without approval; one temporary task created after approval.
- [x] Verify live authentication and persistence by retrieving the existing signed-in task records after redeployment; no production data changed.
- [x] Verify RLS enabled on `tasks` and `artwork_events` and production SQL two-account read isolation. Production write isolation was exercised in disposable CI, not by modifying live records.
- [x] Verify existing feature panels and new quick-start onboarding appear in the live application.

## Coverage limits and follow-up checks

- [ ] A dedicated security advisory review and independent security audit have not been completed; dependency consistency and RLS test results do not imply absence of vulnerabilities.
- [ ] A full manual v1.0 exercise of every previous workflow is not claimed; automated regressions and prior release verifications provide coverage, with the live v1.0 checks above.
- [ ] Repeat complete two-account UI switching and live write-isolation checks using disposable test data if a future production-readiness audit requires them.
- [ ] Complete dedicated mobile-device and accessibility testing; the live browser onboarding and feature panels were verified.

These limitations are disclosed for the early-stage open-source release. Do not invent usage metrics, imply independent certification, or treat the toolkit as production-ready.

Rollback: retain v0.9.0 and the tested v1.0 hosting compatibility commit as recovery points. Do not run the fresh schema on the existing database or change production policies without a separate reviewed migration and explicit approval.
