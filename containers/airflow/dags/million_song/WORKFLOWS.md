# GitHub Actions Workflows Guide

## Overview

> **Note:** The active CI pipeline is `.github/workflows/ci.yml` in the repository root. It runs on pushes and pull
> requests to `master`. The six workflows described below are templates in this folder. GitHub runs workflows only from
> the repository root, so they do not run, and their `main` and `develop` branches do not exist in this repository.

## Workflows

### 1. CI Pipeline (`ci.yml`)

**Triggers:**
- Push to `main` or `develop` branches
- Pull requests to `main` or `develop`
- Manual trigger via GitHub UI

**Jobs:**

#### Test Job
- **Matrix testing** across:
  - Python versions: 3.10, 3.11, 3.12
  - Operating systems: Ubuntu, Windows, macOS
- Runs pytest with coverage reporting
- Uploads test results and coverage reports
- Comments coverage on PRs (requires >80% green, >70% orange)

#### Lint Job
- Black code formatting check
- isort import sorting check
- flake8 linting
- pylint analysis
- mypy type checking
- pydocstyle docstring validation
- radon complexity analysis

#### Security Job
- Bandit security scanning
- Safety vulnerability checking
- pip-audit dependency auditing
- Semgrep SAST analysis
- Dependency review (PR only)
- TruffleHog secret detection

#### Build Job
- Builds Python package
- Validates with twine
- Uploads build artifacts

#### Docker Job
- Builds Docker image (main/develop only)
- Uses BuildKit for caching
- Tags with branch/SHA/version

### 2. Documentation (`docs.yml`)

**Triggers:**
- Push to `main` branch
- Manual trigger

**Jobs:**
- Builds Sphinx documentation
- Deploys to GitHub Pages
- Creates searchable documentation site

### 3. Code Quality (`code-quality.yml`)

**Triggers:**
- Pull requests
- Manual trigger

**Metrics:**
- Cyclomatic complexity
- Maintainability index
- Raw metrics (LOC, LLOC, SLOC)
- Halstead metrics
- Dead code detection
- SonarCloud integration (optional)

**Features:**
- Adds metrics to workflow summary
- Comments on PRs with quality report

### 4. Dependency Update (`dependency-update.yml`)

**Triggers:**
- Every Monday at midnight (scheduled)
- Manual trigger

**Features:**
- Automatically updates dependencies
- Creates PR with updated requirements
- Auto-merges Dependabot minor/patch updates

### 5. Performance Testing (`performance-test.yml`)

**Triggers:**
- Pull requests to `main` (when .py files change)
- Manual trigger

**Features:**
- Runs performance benchmarks
- Memory profiling
- Load testing (manual only)
- Comments results on PRs

### 6. Release (`release.yml`)

**Triggers:**
- Tags matching `v*.*.*` (e.g., v1.0.0)
- Manual trigger with version input

**Features:**
- Creates GitHub release
- Generates changelog automatically
- Builds and uploads packages
- Publishes to PyPI (requires secret)
- Builds Docker images

## Setup Instructions

### 1. Enable GitHub Actions

1. Go to repository settings
2. Navigate to Actions → General
3. Allow all actions and reusable workflows

### 2. Configure Secrets

Add the following secrets in repository settings:

#### Required
- `GITHUB_TOKEN` - Auto-generated, no action needed

#### Optional
- `DOCKER_USERNAME` - Docker Hub username
- `DOCKER_PASSWORD` - Docker Hub password/token
- `PYPI_API_TOKEN` - PyPI API token for publishing
- `SONAR_TOKEN` - SonarCloud token for code analysis
- `CODECOV_TOKEN` - Codecov token (optional, works without)

### 3. Configure Branch Protection

For `main` branch:

1. Go to Settings → Branches
2. Add rule for `main`
3. Enable:
   - ✅ Require a pull request before merging
   - ✅ Require status checks to pass
   - ✅ Require conversation resolution
   - ✅ Required checks:
     - `test`
     - `lint`
     - `security`
     - `build`

### 4. Enable GitHub Pages

1. Go to Settings → Pages
2. Source: GitHub Actions
3. Save

## Workflow Status Badges

Add these to your README:

```markdown
[![CI](https://github.com/username/repo/actions/workflows/ci.yml/badge.svg)](https://github.com/username/repo/actions/workflows/ci.yml)
[![Docs](https://github.com/username/repo/actions/workflows/docs.yml/badge.svg)](https://github.com/username/repo/actions/workflows/docs.yml)
[![Security](https://github.com/username/repo/actions/workflows/ci.yml/badge.svg?event=security)](https://github.com/username/repo/actions/workflows/ci.yml)
```

## Customization

### Modify Test Matrix

Edit `.github/workflows/ci.yml`:

```yaml
strategy:
  matrix:
    python-version: ["3.10", "3.11", "3.12", "3.13"]  # Add 3.13
    os: [ubuntu-latest, windows-latest, macos-latest]
```

### Change Coverage Thresholds

Edit `.github/workflows/ci.yml`:

```yaml
- name: Comment coverage on PR
  with:
    MINIMUM_GREEN: 90   # Change from 80
    MINIMUM_ORANGE: 80  # Change from 70
```

### Adjust Security Scanning

Edit `.github/workflows/ci.yml`:

```yaml
- name: Run Bandit
  run: bandit -r . -ll  # Change -ll to -l for lower severity
```

### Modify Release Schedule

Edit `.github/workflows/dependency-update.yml`:

```yaml
schedule:
  - cron: '0 0 * * 1'  # Change to '0 0 * * 0' for Sunday
```

## Workflow Examples

### Running CI Pipeline

```bash
# Push triggers automatically
git push origin feature-branch

# Or trigger manually
gh workflow run ci.yml
```

### Creating a Release

```bash
# Tag and push
git tag v1.0.0
git push origin v1.0.0

# Or manually via GitHub UI
# Actions → Release → Run workflow → Enter version
```

### Running Performance Tests

```bash
# Via GitHub CLI
gh workflow run performance-test.yml

# Or use GitHub UI
# Actions → Performance Testing → Run workflow
```

## Debugging Workflows

### View Logs

```bash
# List workflow runs
gh run list --workflow=ci.yml

# View specific run
gh run view <run-id>

# View logs
gh run view <run-id> --log
```

### Re-run Failed Jobs

```bash
# Re-run failed jobs
gh run rerun <run-id> --failed

# Re-run all jobs
gh run rerun <run-id>
```

### Test Locally with Act

Install [act](https://github.com/nektos/act):

```bash
# Install act
brew install act  # macOS
# or download from GitHub releases

# Run CI workflow locally
act -j test

# Run specific job
act -j lint

# With secrets
act -j security --secret-file .secrets
```

## Workflow Optimization

### Caching Strategy

All workflows use caching for:
- pip dependencies
- Build artifacts
- Docker layers

### Parallel Execution

Jobs run in parallel when possible:
```
test ────┐
lint ────┼──→ build ──→ notify
security ┘
```

### Conditional Execution

- Docker builds: Only on main/develop
- Dependency review: Only on PRs
- Release: Only on tags
- Performance tests: Only when .py files change

## Monitoring

### Workflow Metrics

Track in GitHub Insights:
- Success rate
- Average duration
- Cost (minutes used)

### Set Up Notifications

1. Watch repository
2. Settings → Notifications
3. Enable: "Actions workflow runs"

### Slack Integration (Optional)

Add to workflow:

```yaml
- name: Notify Slack
  uses: 8398a7/action-slack@v3
  with:
    status: ${{ job.status }}
    webhook_url: ${{ secrets.SLACK_WEBHOOK }}
  if: always()
```

## Cost Management

### GitHub Actions Minutes

- Free tier: 2,000 minutes/month (public repos unlimited)
- Current usage: ~50 minutes per full pipeline
- Estimated monthly runs: 40-60 (depending on activity)

### Optimization Tips

1. Use caching aggressively
2. Skip docs build on feature branches
3. Limit matrix size for PRs
4. Use `paths-ignore` for documentation changes

## Troubleshooting

### Common Issues

#### 1. Tests Fail on Windows
```yaml
# Add platform-specific commands
- name: Install dependencies
  run: |
    if [ "$RUNNER_OS" == "Windows" ]; then
      pip install -r requirements-windows.txt
    else
      pip install -r requirements.txt
    fi
  shell: bash
```

#### 2. Docker Build Timeout
```yaml
# Increase timeout
- name: Build Docker image
  timeout-minutes: 30  # Default is 360
```

#### 3. Coverage Not Uploading
```yaml
# Check coverage.xml exists
- name: Debug coverage
  run: ls -la coverage.xml
```

## Best Practices

1. **Keep workflows DRY** - Use composite actions
2. **Fail fast** - Set `fail-fast: false` in matrix
3. **Use concurrency** - Cancel outdated workflow runs
4. **Secure secrets** - Never log secret values
5. **Version actions** - Pin to specific versions
6. **Test locally** - Use act before pushing

## Additional Resources

- [GitHub Actions Documentation](https://docs.github.com/en/actions)
- [Workflow Syntax](https://docs.github.com/en/actions/reference/workflow-syntax-for-github-actions)
- [Action Marketplace](https://github.com/marketplace?type=actions)
- [Act - Local Testing](https://github.com/nektos/act)

## Support

For issues or questions:
1. Check workflow logs
2. Review this guide
3. Open an issue in the repository
4. Contact the maintainers

---

Last updated: 2025-10-21
