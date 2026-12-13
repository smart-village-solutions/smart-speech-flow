#!/bin/bash
# Grafana Backup Script
# Creates timestamped backups of Grafana database and dashboards

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "${SCRIPT_DIR}/lib/grafana-backup.sh"

BACKUP_DIR="./backups/grafana"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_PATH="${BACKUP_DIR}/${TIMESTAMP}"

echo "Creating Grafana backup at ${BACKUP_PATH}..."

# Create backup directory
mkdir -p "${BACKUP_PATH}"

# Backup Grafana database
if [ -d "./monitoring/grafana" ]; then
    echo "Backing up Grafana database..."
    cp -r ./monitoring/grafana "${BACKUP_PATH}/database"
fi

# Export dashboards via API
export_grafana_dashboards "./.env" "${BACKUP_PATH}/dashboards"

echo "✅ Backup complete: ${BACKUP_PATH}"
echo "To restore: cp -r ${BACKUP_PATH}/database/* ./monitoring/grafana/"
