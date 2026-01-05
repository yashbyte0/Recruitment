#!/bin/bash
# Docker Migration Runner Script for Candidate Deployment System
# Usage: ./run_docker_migration.sh [up|down] [migration_number|all]
#
# Examples:
#   ./run_docker_migration.sh up 001        # Run migration 001
#   ./run_docker_migration.sh up 002        # Run migration 002
#   ./run_docker_migration.sh down 001      # Rollback migration 001
#   ./run_docker_migration.sh up all        # Run all pending migrations

set -e

# Docker container name or ID for PostgreSQL
POSTGRES_CONTAINER="${POSTGRES_CONTAINER:-candidate_deployment-postgres-1}"

# Database configuration
DB_NAME="${DB_NAME:-candidate_deployment}"
DB_USER="${DB_USER:-postgres}"

MIGRATIONS_DIR="$(dirname "$0")"
DIRECTION="${1:-up}"
MIGRATION_NUM="${2:-001}"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

echo_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

echo_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

echo_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

echo_cmd() {
    echo -e "${BLUE}[CMD]${NC} $1"
}

# Validate direction
if [[ "$DIRECTION" != "up" && "$DIRECTION" != "down" ]]; then
    echo_error "Invalid direction: $DIRECTION. Use 'up' or 'down'."
    exit 1
fi

# Check if docker container is running
if ! docker ps --format '{{.Names}}' | grep -q "${POSTGRES_CONTAINER}"; then
    echo_error "PostgreSQL container '${POSTGRES_CONTAINER}' is not running!"
    echo_info "Running containers:"
    docker ps --format '{{.Names}}'
    exit 1
fi

# Function to find migration file by number
find_migration_file() {
    local num=$1
    local direction=$2

    # List of known migration name patterns
    local patterns=(
        "${num}_add_candidate_enhancements"
        "${num}_add_weight_config"
        "${num}_add_required_by_date"
        "${num}_create_location_slots"
        "${num}_make_deployment_fields_optional"
    )

    for pattern in "${patterns[@]}"; do
        local file="${MIGRATIONS_DIR}/${pattern}.${direction}.sql"
        if [[ -f "$file" ]]; then
            echo "$file"
            return 0
        fi
    done

    return 1
}

# Function to run a single migration
run_migration() {
    local num=$1
    local direction=$2
    local file
    file=$(find_migration_file "$num" "$direction")

    if [[ -z "$file" ]]; then
        echo_error "Migration file not found for migration ${num} (${direction})"
        exit 1
    fi

    echo_info "Running migration ${num} (${direction})..."
    echo_info "File: $(basename "$file")"

    # Copy migration file to container
    docker cp "$file" "${POSTGRES_CONTAINER}:/tmp/migration.sql"

    # Run the migration using psql in container
    docker exec -i "${POSTGRES_CONTAINER}" psql -U "$DB_USER" -d "$DB_NAME" -f /tmp/migration.sql

    # Clean up
    docker exec "${POSTGRES_CONTAINER}" rm -f /tmp/migration.sql

    if [[ $? -eq 0 ]]; then
        echo_info "Migration ${num} (${direction}) completed successfully!"
    else
        echo_error "Migration ${num} (${direction}) failed!"
        exit 1
    fi
}

# Function to get all migration numbers
get_all_migrations() {
    # Extract all migration numbers from up files
    for file in "${MIGRATIONS_DIR}"/*.up.sql; do
        if [[ -f "$file" ]]; then
            basename "$file" | sed 's/_[^.]*\.up\.sql//'
        fi
    done | sort -V
}

# Main execution
echo_info "Starting Docker migration for candidate_deployment database..."
echo_info "PostgreSQL Container: ${POSTGRES_CONTAINER}"
echo_info "Database: $DB_NAME"
echo ""

if [[ "$MIGRATION_NUM" == "all" && "$DIRECTION" == "up" ]]; then
    # Run all migrations in order
    echo_info "Running all migrations..."
    for num in $(get_all_migrations); do
        run_migration "$num" "up"
    done
else
    run_migration "$MIGRATION_NUM" "$DIRECTION"
fi

echo ""
echo_info "All migrations completed!"
