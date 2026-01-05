#!/bin/bash
# Migration Runner Script for Candidate Deployment System
# Usage: ./run_migration.sh [up|down] [migration_number]
#
# Examples:
#   ./run_migration.sh up 001        # Run migration 001
#   ./run_migration.sh down 001      # Rollback migration 001
#   ./run_migration.sh up all        # Run all pending migrations

set -e

# Configuration
DB_HOST="${DB_HOST:-postgres}"
DB_PORT="${DB_PORT:-5432}"
DB_NAME="${DB_NAME:-candidate_deployment}"
DB_USER="${DB_USER:-postgres}"
DB_PASSWORD="${DB_PASSWORD:-postgrespassword}"

MIGRATIONS_DIR="$(dirname "$0")"
DIRECTION="${1:-up}"
MIGRATION_NUM="${2:-001}"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

echo_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

echo_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Validate direction
if [[ "$DIRECTION" != "up" && "$DIRECTION" != "down" ]]; then
    echo_error "Invalid direction: $DIRECTION. Use 'up' or 'down'."
    exit 1
fi

# Function to run a single migration
run_migration() {
    local num=$1
    local direction=$2
    local file="${MIGRATIONS_DIR}/${num}_add_candidate_enhancements.${direction}.sql"

    if [[ ! -f "$file" ]]; then
        echo_error "Migration file not found: $file"
        exit 1
    fi

    echo_info "Running migration ${num} (${direction})..."

    # Run the migration using psql
    PGPASSWORD="$DB_PASSWORD" psql \
        -h "$DB_HOST" \
        -p "$DB_PORT" \
        -U "$DB_USER" \
        -d "$DB_NAME" \
        -f "$file"

    if [[ $? -eq 0 ]]; then
        echo_info "Migration ${num} (${direction}) completed successfully!"
    else
        echo_error "Migration ${num} (${direction}) failed!"
        exit 1
    fi
}

# Main execution
echo_info "Starting migration for candidate_deployment database..."
echo_info "Host: $DB_HOST:$DB_PORT"
echo_info "Database: $DB_NAME"
echo ""

if [[ "$MIGRATION_NUM" == "all" && "$DIRECTION" == "up" ]]; then
    # Run all migrations
    for file in "${MIGRATIONS_DIR}"/*_add_candidate_enhancements.up.sql; do
        if [[ -f "$file" ]]; then
            num=$(basename "$file" | cut -d'_' -f1)
            run_migration "$num" "up"
        fi
    done
else
    run_migration "$MIGRATION_NUM" "$DIRECTION"
fi

echo ""
echo_info "All migrations completed!"
