#!/usr/bin/env bash
# Run from the repository root after starting SQL Server and dbt.
set -euo pipefail

target="${1:-}"
case "$target" in
    dev|prod) ;;
    *) echo "Usage: bash scripts/ci/run-dbt-lab.sh dev|prod" >&2; exit 2 ;;
esac

results="part4-artifacts/$target"
target_path="target/part4/$target"
mkdir -p "$results"

# Pipe failures remain failures even when tee writes its copy successfully.
{
    echo "Target: $target"
    docker compose exec -T sqlserver bash /tmp/restore_db.sh
    docker compose exec -T -e DBT_LOG_PATH="$target_path/logs" dbt dbt deps

    dbt_for_target() {
        docker compose exec -T \
            -e DBT_TARGET_PATH="$target_path" -e DBT_LOG_PATH="$target_path/logs" \
            dbt dbt --no-use-colors "$@" --target "$target"
    }

    dbt_for_target debug
    dbt_for_target compile
    dbt_for_target run
    cp "dbt/$target_path/run_results.json" "$results/model-results.json"

    # Keep the test artifact even when dbt exits with a data quality failure.
    test_status=0
    docker compose exec -T dbt rm -f -- "$target_path/run_results.json"
    dbt_for_target test || test_status=$?
    if [[ -f "dbt/$target_path/run_results.json" ]]; then
        cp "dbt/$target_path/run_results.json" "$results/test-results.json"
    fi
    if [[ "$test_status" -ne 0 ]]; then
        exit "$test_status"
    fi

    docker compose exec -T dbt python - "$target_path" "$target" \
        < scripts/ci/check-gold.py
    dbt_for_target docs generate
    mkdir -p "$results/dbt-docs"
    cp "dbt/$target_path/"{index.html,manifest.json,catalog.json} "$results/dbt-docs/"
} 2>&1 | tee "$results/deploy.log"
