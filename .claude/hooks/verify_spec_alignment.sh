#!/usr/bin/env bash
set -euo pipefail

echo "🔍 Running Harness Engineering verification..."

REQUIRED_FILES=(
  "CLAUDE.md"
  "specs/SPEC.md"
  "docs/business/grupo_alen_portfolio.md"
  "docs/okf/sap_bigquery_ontology.yaml"
  "scripts/bigquery/01_create_datasets_and_sap_data.py"
  "scripts/ml/02_train_bqml_models.sql"
)

for file in "${REQUIRED_FILES[@]}"; do
  if [[ ! -f "$file" ]]; then
    echo "❌ HARNESS ERROR: Missing mandatory artifact '$file'"
    exit 1
  fi
done

echo "✅ All baseline Harness artifacts are present and aligned."
