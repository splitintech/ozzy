# ozzy functional readiness audit

30 December 2026 · Reviewed `main` at [e165597758](https://github.com/splitintech/ozzy/commit/e1655977586f36f5a8b27d2ecfcf6cfaf7349572).

**The studio fixture works. Cross-platform backend qualification is blocked on Windows.**

Ozzy includes a React/Tauri studio, a local speech service, voice enrollment and generation jobs, and a Daytona hosting option. Generating a usable result depends on model/runtime availability and a consented reference.

## User workflows and backend coverage

| Workflow | Evidence at this revision | Remaining boundary |
| --- | --- | --- |
| Use the studio | The studio fixture suite passed. The browser job on the audited revision succeeded. | A fixture-driven voice or job state does not assess inference, audio quality or speaker consent. |
| Operate the backend | Source and runbooks cover job lifecycle, artifacts, recovery and hosted setup. Windows CI failed recovery-bundle permissions and concurrent storage-prefix deletion. | Fix and rerun both Windows cases. Obtain a completed macOS run and qualify the packaged app on fresh machines. |
| Generate and retrieve speech | The qualification protocol distinguishes model execution, owner voice acceptance and host performance. | Run a consented start-to-generation-to-download test, recreate the service, recover artifacts and record acceptance. |

## Verification record

| Check | Entry point | Observed result |
| --- | --- | --- |
| studio-fixtures | `npm test` | Passed · 18 passed (18) |

GitHub reported **failure** on the reviewed commit.

- [test (macos-14, arm64)](https://github.com/splitintech/ozzy/actions/runs/51585823739/job/159438834821) — cancelled.
- [test (windows-2022, AMD64)](https://github.com/splitintech/ozzy/actions/runs/51585823739/job/159438834919) — failure.
- [browser](https://github.com/splitintech/ozzy/actions/runs/51585823739/job/159438834421) — success.

The Windows job failed the recovery-bundle file-permission check and the concurrent prefix-deletion check. The macOS job was cancelled. The browser job passed.

## Distribution and hosted evidence

GitHub listed no published release for this repository at the time of review. The source revision is identified above.

The [public engineering page](https://www.splitin.net/engineering/open-internal-tools/ozzy) returned HTTP 200 with Vercel’s `react-request-ssr` response header and a heading in the original HTML. This checks the product page. The workflow results above describe the executable itself.

## Acceptance still open

Restore a green desktop/backend matrix, then document a consented clean-install and hosted generation/recovery cycle on the exact candidate.

## Reviewed source

- [docs/qualification.md](https://github.com/splitintech/ozzy/blob/e1655977586f36f5a8b27d2ecfcf6cfaf7349572/docs/qualification.md)
- [docs/deployment.md](https://github.com/splitintech/ozzy/blob/e1655977586f36f5a8b27d2ecfcf6cfaf7349572/docs/deployment.md)
- [docs/in-app-voice-agent.md](https://github.com/splitintech/ozzy/blob/e1655977586f36f5a8b27d2ecfcf6cfaf7349572/docs/in-app-voice-agent.md)
- [docs/release.md](https://github.com/splitintech/ozzy/blob/e1655977586f36f5a8b27d2ecfcf6cfaf7349572/docs/release.md)
- [tests/test_storage_and_contracts.py](https://github.com/splitintech/ozzy/blob/e1655977586f36f5a8b27d2ecfcf6cfaf7349572/tests/test_storage_and_contracts.py)
