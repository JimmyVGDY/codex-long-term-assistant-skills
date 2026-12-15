<!-- Generated from locales/en/docs/releases/v8.0.0/VALIDATION_REPORT.md; edit that source and run scripts/documentation.py sync. -->

# V8.0.0 Validation Report

During development on Windows Python 3.12.9 the routing, budget and hook suite passed 73 of 75 checks with two environment skips. Engineering and recovery passed 34 of 36 with two skips. Catalog tests cover eight models, three permitted efforts and three roles. Synthetic routing does not establish live availability or execution for each combination.

The tag workflow checks both operating systems, two Python versions and reproducible packages in both languages. Public downloads and deployment are verified after publication.

The combined candidate passed 113 of 117 targeted cases, with four environment skips. The earlier workspace check included an ignored directory. The old full run also encountered a Windows environment restoration issue with empty temporary Git configuration values. Repeat checks isolated host-injected settings without changing user Git configuration.

The Desktop management component installed and verified the candidate in an isolated Windows account directory. The matching reader selected `desktop-catalog-v3` for new work. A separate account inventory query timed out on cold start and succeeded on retry. All 24 standard effort pairs across eight models mapped into the catalog. This does not prove live child execution on each model in a fresh session.

For the revised development snapshot, Windows Python 3.12.9 and Ubuntu Python 3.12.3 each built both languages twice. Corresponding archives matched byte for byte across systems. Tagged artifacts retain their own signed provenance. Corrected directory links passed a strict site build and 57 documentation and release checks.
