# Changelog

## [4.3.8](https://github.com/calvindotsg/mac-upkeep/compare/v4.3.7...v4.3.8) (2026-12-31)


### Tests

* drop cases that repeat another test or never call the tool ([#137](https://github.com/calvindotsg/mac-upkeep/issues/137)) ([c51a6c0](https://github.com/calvindotsg/mac-upkeep/commit/c51a6c07eb4e05da8113413eb72e8236561e8229))


### Documentation

* open the README with the project's new line ([#140](https://github.com/calvindotsg/mac-upkeep/issues/140)) ([348216f](https://github.com/calvindotsg/mac-upkeep/commit/348216f03835ff01e846c8f62de2bf1441b0d68c))


### Miscellaneous

* **deps:** bump typer from 0.29.5 to 0.30.3 in the python group ([#142](https://github.com/calvindotsg/mac-upkeep/issues/142)) ([9522d72](https://github.com/calvindotsg/mac-upkeep/commit/9522d725d61a7a49d0e58499bb7dd5e717e7a65b))
* **gate:** re-pin gate-rules.py to calvindotsg/.github[#37](https://github.com/calvindotsg/mac-upkeep/issues/37) ([#138](https://github.com/calvindotsg/mac-upkeep/issues/138)) ([9175f0c](https://github.com/calvindotsg/mac-upkeep/commit/9175f0ca6c8df911c80b1de487401b58d3d2299d))


### CI/CD

* bump peter-evans/repository-dispatch from 4.0.1 to 4.0.2 in the actions group ([#141](https://github.com/calvindotsg/mac-upkeep/issues/141)) ([a7e0793](https://github.com/calvindotsg/mac-upkeep/commit/a7e0793a6b83d4d53c43f79c8475de19b63b93a2))

## [4.3.7](https://github.com/calvindotsg/mac-upkeep/compare/v4.3.6...v4.3.7) (2026-12-25)


### Miscellaneous

* **deps:** bump the python group with 2 updates ([#135](https://github.com/calvindotsg/mac-upkeep/issues/135)) ([7534930](https://github.com/calvindotsg/mac-upkeep/commit/75349305023fa5ce5a2fb9770cc89ab995ff4831))


### CI/CD

* bump the actions group with 2 updates ([#134](https://github.com/calvindotsg/mac-upkeep/issues/134)) ([f30272e](https://github.com/calvindotsg/mac-upkeep/commit/f30272e875c784e0af6cf4116f6b41e97ada13ef))

## [4.3.6](https://github.com/calvindotsg/mac-upkeep/compare/v4.3.5...v4.3.6) (2026-12-24)


### Bug Fixes

* report interrupted runs, failed tasks and config errors ([#132](https://github.com/calvindotsg/mac-upkeep/issues/132)) ([c62bd7a](https://github.com/calvindotsg/mac-upkeep/commit/c62bd7a914ff2adcebcd192a1b779637e8b249cd))

## [4.3.5](https://github.com/calvindotsg/mac-upkeep/compare/v4.3.4...v4.3.5) (2026-12-17)


### Miscellaneous

* **deps-dev:** bump ruff from 0.17.6 to 0.17.7 in the python group ([#130](https://github.com/calvindotsg/mac-upkeep/issues/130)) ([d4e0630](https://github.com/calvindotsg/mac-upkeep/commit/d4e063036127ca1717d9dc39d686e72adc7ad11d))


### CI/CD

* bump the actions group with 2 updates ([#129](https://github.com/calvindotsg/mac-upkeep/issues/129)) ([5c1288f](https://github.com/calvindotsg/mac-upkeep/commit/5c1288f920aa58f1b8da5f4300123d8d4f7bb918))

## [4.3.4](https://github.com/calvindotsg/mac-upkeep/compare/v4.3.3...v4.3.4) (2026-12-13)


### Bug Fixes

* close five audit gaps in notify, config and env overrides ([#128](https://github.com/calvindotsg/mac-upkeep/issues/128)) ([0874a10](https://github.com/calvindotsg/mac-upkeep/commit/0874a104c06c478dc0caacafc1e45c21184b6b5b))


### Documentation

* match CLAUDE.md to what git_sync, output and config do ([#126](https://github.com/calvindotsg/mac-upkeep/issues/126)) ([3236feb](https://github.com/calvindotsg/mac-upkeep/commit/3236feb120afa6daffdba65800dd82f85caef993))

## [4.3.3](https://github.com/calvindotsg/mac-upkeep/compare/v4.3.2...v4.3.3) (2026-12-12)


### Documentation

* drop then-and-now wording from CLAUDE.md ([#124](https://github.com/calvindotsg/mac-upkeep/issues/124)) ([67ce7c0](https://github.com/calvindotsg/mac-upkeep/commit/67ce7c0c7087cf63863ae11bfd0fbd06c803d265))

## [4.3.2](https://github.com/calvindotsg/mac-upkeep/compare/v4.3.1...v4.3.2) (2026-12-12)


### Miscellaneous

* **deps-dev:** bump ruff from 0.17.3 to 0.17.6 in the python group across 1 directory ([#121](https://github.com/calvindotsg/mac-upkeep/issues/121)) ([8549dd2](https://github.com/calvindotsg/mac-upkeep/commit/8549dd2d55d9a018ee0d9d327c3d1f99bbbb46ed))

## [4.3.1](https://github.com/calvindotsg/mac-upkeep/compare/v4.3.0...v4.3.1) (2026-12-12)


### Bug Fixes

* **status:** count detect-less handler tasks as ready, not "not found" ([#116](https://github.com/calvindotsg/mac-upkeep/issues/116)) ([102e7ec](https://github.com/calvindotsg/mac-upkeep/commit/102e7ecd1fa9da4b252042cae80cf9bd850f4300))


### Documentation

* drop the pytest --cov lines, the dev group has no pytest-cov ([#120](https://github.com/calvindotsg/mac-upkeep/issues/120)) ([cfe95ee](https://github.com/calvindotsg/mac-upkeep/commit/cfe95ee60221774729c14993a34288a893427187))


### Miscellaneous

* **deps:** take typer 0.29 and bound it below 0.30 ([#119](https://github.com/calvindotsg/mac-upkeep/issues/119)) ([16dbb90](https://github.com/calvindotsg/mac-upkeep/commit/16dbb90458661f2cce140b72cc37a64b5d75ea39))
* **gate:** re-pin gate-rules.py (stops-the-gate workflow change is hard; GATE_TRUSTED_JUDGE fails closed) ([#122](https://github.com/calvindotsg/mac-upkeep/issues/122)) ([6f8e9c3](https://github.com/calvindotsg/mac-upkeep/commit/6f8e9c35cac4fc3f1aa97aaee02cfcdb3ccdff4d))
* **gate:** re-pin gate-rules.py, no GitHub review read ([#117](https://github.com/calvindotsg/mac-upkeep/issues/117)) ([18abe61](https://github.com/calvindotsg/mac-upkeep/commit/18abe6116585665ca2b22119279c9dcfbaf97bc0))


### CI/CD

* bump the actions group across 1 directory with 2 updates ([#105](https://github.com/calvindotsg/mac-upkeep/issues/105)) ([bfcda5a](https://github.com/calvindotsg/mac-upkeep/commit/bfcda5a0a645dcd7c295198e4353ca914336acf3))

## [4.3.0](https://github.com/calvindotsg/mac-upkeep/compare/v4.2.5...v4.3.0) (2026-11-28)


### Features

* **git_sync:** fetch through a token wrapper per ssh host with fetch_via ([#104](https://github.com/calvindotsg/mac-upkeep/issues/104)) ([7a30ba1](https://github.com/calvindotsg/mac-upkeep/commit/7a30ba1a707d3cd81f9438c3668f3bc3b602e472))


### Tests

* read both curl wordings of a failed proxy connect, and a midnight-safe anchor case ([#102](https://github.com/calvindotsg/mac-upkeep/issues/102)) ([a76821c](https://github.com/calvindotsg/mac-upkeep/commit/a76821c19ff289971b96864aed4722cf93ef0ef7))


### Documentation

* document notifications and editor_cache, and correct the pnpm row ([#107](https://github.com/calvindotsg/mac-upkeep/issues/107)) ([3439f0f](https://github.com/calvindotsg/mac-upkeep/commit/3439f0f1174292b63551ede35fe3d92602be70b0))


### Miscellaneous

* **deps:** bump the python group across 1 directory with 3 updates ([#101](https://github.com/calvindotsg/mac-upkeep/issues/101)) ([4f2be68](https://github.com/calvindotsg/mac-upkeep/commit/4f2be681ff810fe376ddb11e624a440061e7fc4f))


### CI/CD

* bump the actions group across 1 directory with 5 updates ([#98](https://github.com/calvindotsg/mac-upkeep/issues/98)) ([0e18c8e](https://github.com/calvindotsg/mac-upkeep/commit/0e18c8e76f8c611ccbec29b09024ca18c7659948))

## [4.2.5](https://github.com/calvindotsg/mac-upkeep/compare/v4.2.4...v4.2.5) (2026-10-31)


### Bug Fixes

* pass --yes to mo purge so the monthly task runs unattended ([#99](https://github.com/calvindotsg/mac-upkeep/issues/99)) ([243f024](https://github.com/calvindotsg/mac-upkeep/commit/243f024eaa4f3df67ad0d80afe58f59b2f431690))

## [4.2.4](https://github.com/calvindotsg/mac-upkeep/compare/v4.2.3...v4.2.4) (2026-10-28)


### Bug Fixes

* **git_sync:** skip repos whose ssh agent cannot sign instead of timing out on each ([#97](https://github.com/calvindotsg/mac-upkeep/issues/97)) ([65d9203](https://github.com/calvindotsg/mac-upkeep/commit/65d9203076609b975de8d7521f26eeffdecc4321))


### Miscellaneous

* **gate:** add ./gate, one command for every PR check ([#93](https://github.com/calvindotsg/mac-upkeep/issues/93)) ([345f8eb](https://github.com/calvindotsg/mac-upkeep/commit/345f8ebb509a093cef02908726d341779534fd20))
* **gate:** vendor gate-rules 2a549f9 (F12 base, F7 bytes) ([#95](https://github.com/calvindotsg/mac-upkeep/issues/95)) ([34a5ff5](https://github.com/calvindotsg/mac-upkeep/commit/34a5ff573e825038b5fff07536a48fb576818030))
* **gate:** vendor gate-rules 86ac4f7 (binary files listed with their size) ([#96](https://github.com/calvindotsg/mac-upkeep/issues/96)) ([2e55908](https://github.com/calvindotsg/mac-upkeep/commit/2e559081cc434c4e20cd99efdf3bade810e2f621))

## [4.2.3](https://github.com/calvindotsg/mac-upkeep/compare/v4.2.2...v4.2.3) (2026-10-16)


### Bug Fixes

* git_sync merges @{upstream} instead of pulling FETCH_HEAD ([#91](https://github.com/calvindotsg/mac-upkeep/issues/91)) ([ef6a044](https://github.com/calvindotsg/mac-upkeep/commit/ef6a04400d8b738a29b1abc5600a93d9c3c3e472))

## [4.2.2](https://github.com/calvindotsg/mac-upkeep/compare/v4.2.1...v4.2.2) (2026-10-13)


### Miscellaneous

* **deps:** bump the python group across 1 directory with 2 updates ([#76](https://github.com/calvindotsg/mac-upkeep/issues/76)) ([5306df7](https://github.com/calvindotsg/mac-upkeep/commit/5306df7577df89262800f2eed0933dd2d01a245d))


### CI/CD

* bump astral-sh/setup-uv from 10.0.1 to 10.2.0 in the actions group across 1 directory ([#81](https://github.com/calvindotsg/mac-upkeep/issues/81)) ([8210bc2](https://github.com/calvindotsg/mac-upkeep/commit/8210bc211fc87e5900fbe0b0ea6eb6cc09ff4ace))

## [4.2.1](https://github.com/calvindotsg/mac-upkeep/compare/v4.2.0...v4.2.1) (2026-10-12)


### Bug Fixes

* log a handler's summary when it succeeds ([#86](https://github.com/calvindotsg/mac-upkeep/issues/86)) ([7edd56e](https://github.com/calvindotsg/mac-upkeep/commit/7edd56e2f6ace954d9b148a9869da995b80542de))

## [4.2.0](https://github.com/calvindotsg/mac-upkeep/compare/v4.1.0...v4.2.0) (2026-10-11)


### Features

* fetch repos git_sync will not pull, and allow one run at a time ([#84](https://github.com/calvindotsg/mac-upkeep/issues/84)) ([0d4c11b](https://github.com/calvindotsg/mac-upkeep/commit/0d4c11b891246775fd384de2b8d9bf6e7a5b0651))

## [4.1.0](https://github.com/calvindotsg/mac-upkeep/compare/v4.0.2...v4.1.0) (2026-09-20)


### Features

* anchor a weekly task to a day of the week ([#82](https://github.com/calvindotsg/mac-upkeep/issues/82)) ([cbdc092](https://github.com/calvindotsg/mac-upkeep/commit/cbdc092d960336571ba2357b127f51a22df325c3))

## [4.0.2](https://github.com/calvindotsg/mac-upkeep/compare/v4.0.1...v4.0.2) (2026-09-10)


### Bug Fixes

* ask a timed-out task to stop before killing it ([#77](https://github.com/calvindotsg/mac-upkeep/issues/77)) ([c5cf9bc](https://github.com/calvindotsg/mac-upkeep/commit/c5cf9bc57cb6974e66a3760e4845568e887e5893))


### Documentation

* correct the release-PR triage advice -- snooze breaks the release lane ([#73](https://github.com/calvindotsg/mac-upkeep/issues/73)) ([31a1fa8](https://github.com/calvindotsg/mac-upkeep/commit/31a1fa8d356c0bdc96466f109e6a9db17c2f6d72))
* record how a release PR is triaged and where the formula's pins come from ([#71](https://github.com/calvindotsg/mac-upkeep/issues/71)) ([70e20ac](https://github.com/calvindotsg/mac-upkeep/commit/70e20ac7815a9ced917a0a6d43ccfa10e905c64f))


### Miscellaneous

* **deps:** bump the python group with 2 updates ([#69](https://github.com/calvindotsg/mac-upkeep/issues/69)) ([f565a1b](https://github.com/calvindotsg/mac-upkeep/commit/f565a1bd61a10d0a68ceebee6a5b9a6c4d03cb85))
* raise the pytest floor past CVE-2025-71176 and enable uv version updates ([#67](https://github.com/calvindotsg/mac-upkeep/issues/67)) ([41abc64](https://github.com/calvindotsg/mac-upkeep/commit/41abc642c733fcdedd51decc002afbb4163a63a9))


### CI/CD

* bump the actions group across 1 directory with 2 updates ([#56](https://github.com/calvindotsg/mac-upkeep/issues/56)) ([15080a5](https://github.com/calvindotsg/mac-upkeep/commit/15080a585874f6e453430fbed98035cea0faa8a6))
* parse the squash body wrapped, as GitHub actually writes it ([#79](https://github.com/calvindotsg/mac-upkeep/issues/79)) ([17eaf43](https://github.com/calvindotsg/mac-upkeep/commit/17eaf43fa61a42fdfc914ba36e08cd17287d4999))
* parse the squash message, not just the PR commits ([#70](https://github.com/calvindotsg/mac-upkeep/issues/70)) ([0c6677c](https://github.com/calvindotsg/mac-upkeep/commit/0c6677ce9bb814a49a10307e0c56d68cfa409bef))
* stop the new parse guard rejecting every release PR ([#80](https://github.com/calvindotsg/mac-upkeep/issues/80)) ([2047dcf](https://github.com/calvindotsg/mac-upkeep/commit/2047dcff291e74ed51d4bb020e74560d84d9f5a1))

## [4.0.1](https://github.com/calvindotsg/mac-upkeep/compare/v4.0.0...v4.0.1) (2026-08-20)


### Bug Fixes

* block per-URL proxy redirection and refuse repositories declaring it ([#66](https://github.com/calvindotsg/mac-upkeep/issues/66)) ([3dd74a9](https://github.com/calvindotsg/mac-upkeep/commit/3dd74a90e0e4278557397d5dd8809f6348a3ae32))
* **ci:** drop the unused token scopes from bump-tap ([#61](https://github.com/calvindotsg/mac-upkeep/issues/61)) ([19a6540](https://github.com/calvindotsg/mac-upkeep/commit/19a65400d7a8a23efe17f27392f4d01a9ecbe38d))
* close the git signature-verification sink; sanitise output at the sink ([#63](https://github.com/calvindotsg/mac-upkeep/issues/63)) ([c3d98f8](https://github.com/calvindotsg/mac-upkeep/commit/c3d98f8c7b17478284380d4d1c5c7dcbc11b80a8))


### CI/CD

* harden pr-checks against the PR checkout and narrow release permissions ([#65](https://github.com/calvindotsg/mac-upkeep/issues/65)) ([ea9a1b7](https://github.com/calvindotsg/mac-upkeep/commit/ea9a1b78d5413ce1fa4a4d64d80f40843378ea4a))

## [4.0.0](https://github.com/calvindotsg/mac-upkeep/compare/v3.0.4...v4.0.0) (2026-08-20)


### ⚠ BREAKING CHANGES

* mole no longer runs as root. `mac-upkeep setup` emits no sudoers rules, `mo_clean` runs unprivileged and skips system-level cleanup, and `mo_optimize` is disabled by default because unattended it would raise a macOS password dialog. Existing installs must remove the old grant manually, since `brew upgrade` does not:

### Features

* run mole as the invoking user and stop emitting sudoers rules ([#58](https://github.com/calvindotsg/mac-upkeep/issues/58)) ([7cf612e](https://github.com/calvindotsg/mac-upkeep/commit/7cf612ec76c4292b37581f61ade0b6ee4ab1c680))

## [3.0.4](https://github.com/calvindotsg/mac-upkeep/compare/v3.0.3...v3.0.4) (2026-08-20)


### Bug Fixes

* close six findings from security audit run-1 ([#53](https://github.com/calvindotsg/mac-upkeep/issues/53)) ([c83f865](https://github.com/calvindotsg/mac-upkeep/commit/c83f86587c435a07356639a06c26300a829d67cc))


### CI/CD

* harden the release pipeline against findings F-05, F-06 and F-11 ([#54](https://github.com/calvindotsg/mac-upkeep/issues/54)) ([1d1fb5f](https://github.com/calvindotsg/mac-upkeep/commit/1d1fb5fd2e99e0e0d9bc6bd72da34e244fce44f4))

## [3.0.3](https://github.com/calvindotsg/mac-upkeep/compare/v3.0.2...v3.0.3) (2026-08-17)


### Bug Fixes

* report handler tasks as dry-run instead of as having executed ([#51](https://github.com/calvindotsg/mac-upkeep/issues/51)) ([1db8054](https://github.com/calvindotsg/mac-upkeep/commit/1db8054d65da313f6fe4d51f00932d126fc59c79))

## [3.0.2](https://github.com/calvindotsg/mac-upkeep/compare/v3.0.1...v3.0.2) (2026-08-16)


### CI/CD

* use client-id instead of the deprecated app-id input ([#49](https://github.com/calvindotsg/mac-upkeep/issues/49)) ([35d9831](https://github.com/calvindotsg/mac-upkeep/commit/35d9831418bdadc3b045dffdce12f1070d556df5))

## [3.0.1](https://github.com/calvindotsg/mac-upkeep/compare/v3.0.0...v3.0.1) (2026-08-16)


### Bug Fixes

* use absolute README links so they resolve on PyPI ([#47](https://github.com/calvindotsg/mac-upkeep/issues/47)) ([03804b3](https://github.com/calvindotsg/mac-upkeep/commit/03804b338c0b3dbb5f2665164cd8305d89be044b))

## [3.0.0](https://github.com/calvindotsg/mac-upkeep/compare/v2.5.1...v3.0.0) (2026-08-16)


### ⚠ BREAKING CHANGES

* existing installs must reinstall /etc/sudoers.d/mac-upkeep. The sudoers file is installed manually, so `brew upgrade` never updates it. Releases before 3.0.0 generated `env_keep += "HOME"`, which leaves USER set to root while HOME points at the user's home, causing mole to run `diskutil resetUserPermissions / 0` once a week. Reinstall with: `mac-upkeep setup > /tmp/s && sudo visudo -cf /tmp/s && sudo install -m 0440 -o root -g wheel /tmp/s /etc/sudoers.d/mac-upkeep`

### Bug Fixes

* maintenance audit — sudoers env_keep, retry backoff, test isolation ([#45](https://github.com/calvindotsg/mac-upkeep/issues/45)) ([1121584](https://github.com/calvindotsg/mac-upkeep/commit/1121584ee5ed550b629fc60566da71c73764e124))

## [2.5.1](https://github.com/calvindotsg/mac-upkeep/compare/v2.5.0...v2.5.1) (2026-06-15)


### Bug Fixes

* show handler tasks as ready in tasks dashboard, not "not found" ([#43](https://github.com/calvindotsg/mac-upkeep/issues/43)) ([788646a](https://github.com/calvindotsg/mac-upkeep/commit/788646aff95bb05f7589227691fd43b736f47ddc))

## [2.5.0](https://github.com/calvindotsg/mac-upkeep/compare/v2.4.2...v2.5.0) (2026-06-15)


### Features

* add editor_cache task for Notion/Zed caches mole misses ([#41](https://github.com/calvindotsg/mac-upkeep/issues/41)) ([fd4d3e6](https://github.com/calvindotsg/mac-upkeep/commit/fd4d3e63968f88528095e7700f53dbf02f3d1fc8))

## [2.4.2](https://github.com/calvindotsg/mac-upkeep/compare/v2.4.1...v2.4.2) (2026-06-15)


### Bug Fixes

* git_sync timeout resilience + disable broken pnpm store-prune ([#39](https://github.com/calvindotsg/mac-upkeep/issues/39)) ([c9b2665](https://github.com/calvindotsg/mac-upkeep/commit/c9b2665cb9be85d4f49b39aa967ab001473f5b22))

## [2.4.1](https://github.com/calvindotsg/mac-upkeep/compare/v2.4.0...v2.4.1) (2026-04-22)


### Bug Fixes

* correct Mole link in README to tw93/Mole ([#37](https://github.com/calvindotsg/mac-upkeep/issues/37)) ([6f0b1ff](https://github.com/calvindotsg/mac-upkeep/commit/6f0b1ff5ba107ab9b9aab0242c823e5aaf4e1a08))

## [2.4.0](https://github.com/calvindotsg/mac-upkeep/compare/v2.3.0...v2.4.0) (2026-04-20)


### Features

* add git_sync task with daily frequency and handler dispatch ([#35](https://github.com/calvindotsg/mac-upkeep/issues/35)) ([5f4628f](https://github.com/calvindotsg/mac-upkeep/commit/5f4628f5eaae9ddc6941fff72c2eb4cd841390ee))

## [2.3.0](https://github.com/calvindotsg/mac-upkeep/compare/v2.2.1...v2.3.0) (2026-04-13)


### Features

* add next scheduled run visibility to tasks and run ([6317ce1](https://github.com/calvindotsg/mac-upkeep/commit/6317ce18c041a8f29a8e8534a061bfd3aec24343))
* add next scheduled run visibility to tasks and run ([34dbe93](https://github.com/calvindotsg/mac-upkeep/commit/34dbe93fab3781d7ce669c852b6c06eb0ab8d5ca))
* redesign status command as scheduling dashboard ([#34](https://github.com/calvindotsg/mac-upkeep/issues/34)) ([86ca27c](https://github.com/calvindotsg/mac-upkeep/commit/86ca27cb7f7b1fd8878996552246061ebdd6d598))

## [2.2.1](https://github.com/calvindotsg/mac-upkeep/compare/v2.2.0...v2.2.1) (2026-04-09)


### Miscellaneous

* improve PyPI metadata and CI coverage ([#30](https://github.com/calvindotsg/mac-upkeep/issues/30)) ([7428b61](https://github.com/calvindotsg/mac-upkeep/commit/7428b610d1523d0e4b22e397185ad68e01240940))

## [2.2.0](https://github.com/calvindotsg/mac-upkeep/compare/v2.1.2...v2.2.0) (2026-04-09)


### Features

* suppress notification when all tasks skipped on boot ([62809e6](https://github.com/calvindotsg/mac-upkeep/commit/62809e6d8f1b687ec867691cdda1e86f81cd8dbd))
* suppress notification when all tasks skipped on boot ([8ae588c](https://github.com/calvindotsg/mac-upkeep/commit/8ae588cf9db5b4d3d117ba7a6fcc3f84104551c2))


### Bug Fixes

* update record.sh paths after demo.gif relocation ([#25](https://github.com/calvindotsg/mac-upkeep/issues/25)) ([ed59912](https://github.com/calvindotsg/mac-upkeep/commit/ed599128457e4aed64a7a2aa932c4a893d68d07c))


### Documentation

* align README, llms.txt, and reusable-patterns with RunAtLoad ([4e26c42](https://github.com/calvindotsg/mac-upkeep/commit/4e26c42e1aa02a2004d9fa76c9282f2563206f11))
* update scheduling docs for RunAtLoad ([eae69eb](https://github.com/calvindotsg/mac-upkeep/commit/eae69eb96bfef82b6fb5ae6675590c965fa5f971))


### CI/CD

* derive release bot identity dynamically from app-slug ([#27](https://github.com/calvindotsg/mac-upkeep/issues/27)) ([afc085a](https://github.com/calvindotsg/mac-upkeep/commit/afc085ae660b45373ca9b68047abd7612bdd4ec2))

## [2.1.2](https://github.com/calvindotsg/mac-upkeep/compare/v2.1.1...v2.1.2) (2026-04-09)


### Documentation

* use absolute URL for demo GIF, move to demo/ ([#23](https://github.com/calvindotsg/mac-upkeep/issues/23)) ([4b995cc](https://github.com/calvindotsg/mac-upkeep/commit/4b995cca20df73d39604bd1bcadf666ca4eeb213))

## [2.1.1](https://github.com/calvindotsg/mac-upkeep/compare/v2.1.0...v2.1.1) (2026-04-08)


### Documentation

* rewrite README and CLAUDE.md for public audience ([#21](https://github.com/calvindotsg/mac-upkeep/issues/21)) ([710712d](https://github.com/calvindotsg/mac-upkeep/commit/710712d317b560d6039fca6aeaa33dae5f5f4e50))


### Miscellaneous

* update repository URLs after GitHub rename ([#19](https://github.com/calvindotsg/mac-upkeep/issues/19)) ([ec97db4](https://github.com/calvindotsg/mac-upkeep/commit/ec97db45be8b9797f400ff45a329959a388efeab))

## [2.1.0](https://github.com/calvindotsg/maintenance/compare/v2.0.0...v2.1.0) (2026-04-08)


### Features

* custom task support, detect auto-inference, validation ([#16](https://github.com/calvindotsg/maintenance/issues/16)) ([d8af4e6](https://github.com/calvindotsg/maintenance/commit/d8af4e62620ebbf1088e0e55c9faf7cdbe0f0785))
* PyPI publishing and platform guard ([#18](https://github.com/calvindotsg/maintenance/issues/18)) ([af5e341](https://github.com/calvindotsg/maintenance/commit/af5e341e0798e7cd5e997de5d9dea17897ff369e))

## [2.0.0](https://github.com/calvindotsg/maintenance/compare/v1.2.1...v2.0.0) (2026-04-08)


### ⚠ BREAKING CHANGES

* Package renamed from maintenance to mac-upkeep.

### Features

* rename package to mac-upkeep ([#15](https://github.com/calvindotsg/maintenance/issues/15)) ([aef9e86](https://github.com/calvindotsg/maintenance/commit/aef9e8604f3c3a95286f06274e7737d81ec1dc5a))
* TOML-driven task registry + init/show-config commands ([#12](https://github.com/calvindotsg/maintenance/issues/12)) ([23a7f0b](https://github.com/calvindotsg/maintenance/commit/23a7f0b53931eae733a8a7bf9cf141e5c0460797))


### Documentation

* update README and CLAUDE.md for TOML-driven architecture ([#14](https://github.com/calvindotsg/maintenance/issues/14)) ([2ce0583](https://github.com/calvindotsg/maintenance/commit/2ce058350b5d0665113ec3064d299ce777709a30))


### CI/CD

* keep uv.lock in sync with release-please version bumps ([#10](https://github.com/calvindotsg/maintenance/issues/10)) ([d6a81a9](https://github.com/calvindotsg/maintenance/commit/d6a81a9c72cb3a764708d74e505b0f5a86a14697))

## [1.2.1](https://github.com/calvindotsg/maintenance/compare/v1.2.0...v1.2.1) (2026-04-07)


### Bug Fixes

* --force filter, frequency scheduling, task discoverability ([#9](https://github.com/calvindotsg/maintenance/issues/9)) ([26a5ac1](https://github.com/calvindotsg/maintenance/commit/26a5ac123406836266480f246ba4c7f1b8789cd7))


### Documentation

* **claude:** document v1.2.0 patterns for AI agent effectiveness ([#7](https://github.com/calvindotsg/maintenance/issues/7)) ([a6d5f0d](https://github.com/calvindotsg/maintenance/commit/a6d5f0dca8c51cb2b97e71ea35c95771f9fb8abf))

## [1.2.0](https://github.com/calvindotsg/maintenance/compare/v1.1.1...v1.2.0) (2026-04-07)


### Features

* add brew tasks, frequency scheduling, live TUI, and actionable notifications ([#5](https://github.com/calvindotsg/maintenance/issues/5)) ([9ee2381](https://github.com/calvindotsg/maintenance/commit/9ee23811fa60fbb483b4ff695aabc92a8c23899c))

## [1.1.1](https://github.com/calvindotsg/maintenance/compare/v1.1.0...v1.1.1) (2026-04-06)


### Bug Fixes

* **tasks:** close stdin and add --force to uv cache prune ([#4](https://github.com/calvindotsg/maintenance/issues/4)) ([4692060](https://github.com/calvindotsg/maintenance/commit/46920604eaccf8e8402d8cb0e70bb3c0e4b22606))


### Documentation

* **claude:** add release-please manifest and token scoping constraints ([8cd3775](https://github.com/calvindotsg/maintenance/commit/8cd377570eb332fe00ef1367fc1743af84b2e667))

## [1.1.0](https://github.com/calvindotsg/maintenance/compare/v1.0.0...v1.1.0) (2026-04-05)


### Features

* rich output, macOS notifications, and tap automation ([#1](https://github.com/calvindotsg/maintenance/issues/1)) ([c0d9577](https://github.com/calvindotsg/maintenance/commit/c0d9577c13dcf4902af37b3c4a72d448fb9e93a3))


### Bug Fixes

* add chmod 0440 to sudoers setup instructions ([060d848](https://github.com/calvindotsg/maintenance/commit/060d848de637e9db72168336d04ac516d2fb3ec4))


### Miscellaneous

* add release-please manifest and gitignore .scratchpad ([0e8d983](https://github.com/calvindotsg/maintenance/commit/0e8d983826ec2735667ed321e8ee77a5c2175343))
