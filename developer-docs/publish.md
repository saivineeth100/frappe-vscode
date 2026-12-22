# Publishing to the VS Code Marketplace

The Marketplace identifier is `saivineeth.frappe-vscode`. To prepare and verify a release, use the [packaging and release procedure](release-procedure.md) for exact dependency pins, platform targets, VSIX verification, artifact hashes, release credentials and owner authorization.

CI never publishes. A matching tag identifies the intended release; it does not by itself authorize publication. Promote the exact immutable artifact that passed the applicable [release gates](verification-and-release.md). Do not rebuild the package at promotion time or bypass required platform qualification. Keep Marketplace credentials confined to the authorized publication job.

For release notes, update [CHANGELOG.md](../CHANGELOG.md) only for verified changes. For supported versions and installation problems, direct users to [SUPPORT.md](../SUPPORT.md).
