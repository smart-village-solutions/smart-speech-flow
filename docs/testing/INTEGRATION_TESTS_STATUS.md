# Integration test status

Use the CI results for the revision under review or run the relevant suites locally. A passing test run applies to its revision, configuration, and test environment.

| Evidence | Where to check |
| --- | --- |
| Gateway unit and REST contract checks | [Developer test commands](../DEVELOPER_GUIDE.en.md#6-testing) and [REST contract tests](../../tests/gateway_contract/) |
| Frontend unit and browser tests | [Frontend package commands](../../services/frontend/README.md#local-development) and [browser test project](../../services/frontend/e2e/) |
| Model, realtime, and deployment integration | [Testing guide](TESTING_GUIDE.md) and [tester release check](../operations/runbooks/tester-release-check.md) |
| Manual audio and accessibility scenarios | [Audio recording test matrix](AUDIO_RECORDING_TEST_MATRIX.md). Record the installation, build, browser, device, and observed result for each scenario. |

The [audio recording test summary](AUDIO_RECORDING_TEST_SUMMARY.md) records results for the original feature release. The [model and accessibility evidence](../architecture/models.md#accessibility-fairness-and-known-limitations) describes the open questions for the complete application.
