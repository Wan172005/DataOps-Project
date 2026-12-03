#!/usr/bin/env bash
set -euo pipefail

sha="$GITHUB_SHA"
if [[ -n "$ROLLBACK_RUN_ID" ]]; then
    if [[ ! "$ROLLBACK_RUN_ID" =~ ^[0-9]+$ ]]; then
        echo "Rollback requires a numeric deployment run ID." >&2
        exit 2
    fi

    release=$(gh api "repos/$GITHUB_REPOSITORY/actions/runs/$ROLLBACK_RUN_ID")
    sha=$(jq -er --arg repo "$GITHUB_REPOSITORY" --arg branch "$GITHUB_REF_NAME" '
        select(.path == ".github/workflows/dbt-deploy.yml"
            and .head_repository.full_name == $repo
            and .head_branch == $branch
            and .event == "push"
            and .conclusion == "success")
        | .head_sha
    ' <<< "$release") || {
        echo "Choose a successful push deployment on $GITHUB_REF_NAME." >&2
        exit 1
    }
    git merge-base --is-ancestor "$sha" "$GITHUB_SHA"
fi
printf 'sha=%s\n' "$sha" >> "$GITHUB_OUTPUT"
printf 'Selected release %s for %s\n' "$sha" "$GITHUB_REF_NAME"
