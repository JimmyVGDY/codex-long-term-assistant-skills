<!-- Generated from locales/en/docs/releases/v8.0.0/VALIDATION_REPORT.md; edit that source and run scripts/documentation.py sync. -->

# V8.0.0 Validation Report

During development on Windows Python 3.12.9 the routing, budget and hook suite passed 73 of 75 checks with two environment skips. Engineering and recovery passed 34 of 36 with two skips. Catalog tests cover eight models, three permitted efforts and three roles. Synthetic routing does not establish live availability or execution for each combination.

The tag workflow checks both operating systems, two Python versions and reproducible packages in both languages. Public downloads and deployment are verified after publication.

The combined candidate passed 113 of 117 targeted cases, with four environment skips. The earlier workspace check included an ignored directory. The old full run also encountered a Windows environment restoration issue with empty temporary Git configuration values. Repeat checks isolated host-injected settings without changing user Git configuration.
