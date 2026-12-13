# Maintaining the profile

This is the GitHub profile repository for Peder Klockmann (zevarix).

- Edit the introduction, project links and engineering philosophy in README.md.
- Edit the curated public project catalog and palette definitions in scripts/update_profile.py.
- Run python3 scripts/update_profile.py with GitHub CLI authenticated to fetch current public data, then python3 scripts/validate_profile.py.
- The refresh workflow runs daily or on demand. It uses the repository-scoped GitHub Actions token; no custom credential is needed.
- Do not expose private repositories, infrastructure, private activity, secrets, or internal metrics.
- The chart uses GitHub's public events feed (which is bounded and incomplete), not the contribution calendar. A stable release is included only when GitHub returns a published, non-prerelease release.
- Static artwork and project cards are stored in this repository, including light and dark variants.

- Technology badges are static, locally hosted SVGs. See assets/badges/README.md for pinned Devicon attribution and the MIT license.
