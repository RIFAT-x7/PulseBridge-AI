# Working on PulseBridge
Keep all private audio, participant identifiers, credentials, generated model artifacts, logs and test databases under ignored directories. Operate locally. Never publish or deploy without authorization. Use synthetic identities. Physical hardware bench development is authorized with synthetic test signals. Human or patient testing and clinical use are prohibited.
Each workstream owns its directories. Coordinate API changes before updating a client. A milestone closes after running its tests, recording evidence and committing the scoped changes. Use COMPLETE, PARTIAL, BLOCKED or NOT TESTED with evidence. Separate native tests, firmware builds, simulation and physical validation.

## Private GitHub development

- Start by checking the branch, working tree and configured remote. Preserve completed work and existing local changes.
- Run focused smoke tests and make meaningful commits for completed milestones. Update [project status](docs/PROJECT_STATUS.md) and the [development log](docs/DEVELOPMENT_LOG.md) when milestone status changes. Update [hardware bring-up](docs/HARDWARE_BRINGUP.md) when wiring, firmware configuration or device requirements change.
- Keep source datasets, audio, participant records, credentials, databases, logs, private keys and generated weights or firmware binaries outside Git. Check staged files and any newly reachable history before pushing.
- Push eligible completed commits to the owner's private `RIFAT-x7/PulseBridge-AI` repository using the intended branch and its upstream. Verify the target owner and private visibility before sending data. Force-pushes and destructive Git operations require explicit approval.
- Report the final commit, push status and important changes.
