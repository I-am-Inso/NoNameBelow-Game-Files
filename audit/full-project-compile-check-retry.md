# Full project recovery check retry

The temporary Release publication request now explicitly sends the repository-scoped GitHub Actions token in its Authorization header. This is required before the workflow can download the draft Release assets and continue the full-project recovery/parse comparison.
