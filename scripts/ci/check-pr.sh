#!/usr/bin/env bash
set -euo pipefail

# GitHub supplies the title and commit IDs as environment variables.
title_pattern='^(feat|fix|docs|refactor|test|ci|build|chore|perf|style|revert)(\([a-zA-Z0-9._/-]+\))?!?: .+'
if [[ ! "$PR_TITLE" =~ $title_pattern ]]; then
    echo 'Use a title such as "feat(dbt): add a sales model".' >&2
    exit 1
fi
git merge-tree --write-tree "$PR_BASE" "$PR_HEAD" >/dev/null || {
    echo 'The pull request has a merge conflict.' >&2
    exit 1
}

limit=$((5 * 1024 * 1024))
git diff --name-only --diff-filter=ACMR -z "$PR_BASE...$PR_HEAD" |
    while IFS= read -r -d '' file; do
        bytes=$(git cat-file -s "$PR_HEAD:$file")
        if (( bytes > limit )); then
            printf 'File exceeds 5 MiB: %s (%s bytes)\n' "$file" "$bytes" >&2
            exit 1
        fi
    done

git diff --check "$PR_BASE...$PR_HEAD"
echo "PR checks passed: title, 5 MiB file limit, merge and conflict markers."
