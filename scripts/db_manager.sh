#!/bin/bash

# Conflict Radar Database Management Script
# Usage: ./db_manager.sh [command]

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Load environment variables
source /var/www/conflictradar/.env

DB_CONTAINER="conflictradar_postgres"
DB_NAME="${POSTGRES_DB}"
DB_USER="${POSTGRES_USER}"
DB_PASSWORD="${POSTGRES_PASSWORD}"

# Function to execute SQL
exec_sql() {
    docker exec $DB_CONTAINER psql -U $DB_USER -d $DB_NAME -c "$1"
}

# Function to execute SQL file
exec_sql_file() {
    docker exec -i $DB_CONTAINER psql -U $DB_USER -d $DB_NAME < "$1"
}

# Function to show help
show_help() {
    echo "Conflict Radar Database Manager"
    echo ""
    echo "Usage: $0 [command]"
    echo ""
    echo "Commands:"
    echo "  init              Initialize database from scratch"
    echo "  backup            Create a full database backup"
    echo "  restore [file]    Restore database from backup"
    echo "  stats             Show database statistics"
    echo "  vacuum            Run VACUUM ANALYZE"
    echo "  health            Check database health"
    echo "  shell             Open psql shell"
    echo "  help              Show this help"
}

# Initialize database
init_db() {
    echo -e "${YELLOW}Initializing database...${NC}"
    
    # Run initialization scripts
    echo "Creating database schema..."
    exec_sql_file /var/www/conflictradar/scripts/init-db.sql
    
    echo -e "${GREEN}✅ Database initialized successfully!${NC}"
}

# Backup database
backup_db() {
    BACKUP_DIR="/var/www/conflictradar/backups/db"
    mkdir -p $BACKUP_DIR
    
    DATE=$(date +"%Y%m%d_%H%M%S")
    BACKUP_FILE="$BACKUP_DIR/conflictradar_$DATE.sql"
    
    echo -e "${YELLOW}Creating database backup...${NC}"
    
    docker exec $DB_CONTAINER pg_dump -U $DB_USER -d $DB_NAME -Fc > $BACKUP_FILE
    
    echo -e "${GREEN}✅ Backup created: ${BACKUP_FILE}${NC}"
    
    # Keep only last 30 days of backups
    find $BACKUP_DIR -name "*.sql" -mtime +30 -delete
}

# Restore database
restore_db() {
    if [ -z "$1" ]; then
        echo -e "${RED}Please specify backup file to restore${NC}"
        echo "Usage: $0 restore /path/to/backup.sql"
        exit 1
    fi
    
    BACKUP_FILE="$1"
    
    if [ ! -f "$BACKUP_FILE" ]; then
        echo -e "${RED}Backup file not found: $BACKUP_FILE${NC}"
        exit 1
    fi
    
    echo -e "${YELLOW}Restoring database from backup...${NC}"
    
    cat "$BACKUP_FILE" | docker exec -i $DB_CONTAINER pg_restore -U $DB_USER -d $DB_NAME -1
    
    echo -e "${GREEN}✅ Database restored!${NC}"
}

# Show database statistics (Basic)
stats() {
    echo -e "${YELLOW}📊 Database Statistics:${NC}"
    echo ""
    
    EVENT_COUNT=$(exec_sql "SELECT COUNT(*) FROM events;" | tail -n 3 | head -n 1 | tr -d ' ')
    echo "📅 Total Events: $EVENT_COUNT"
    
    DB_SIZE=$(docker exec $DB_CONTAINER psql -U $DB_USER -d $DB_NAME -c "SELECT pg_size_pretty(pg_database_size('$DB_NAME'));" | tail -n 3 | head -n 1 | awk '{$1=$1};1')
    echo "💾 Database Size: ${DB_SIZE}"
}

# Run vacuum analyze
vacuum_db() {
    echo -e "${YELLOW}Running VACUUM ANALYZE...${NC}"
    exec_sql "VACUUM ANALYZE;"
    echo -e "${GREEN}✅ Database optimized!${NC}"
}

# Health check
health_check() {
    echo -e "${YELLOW}🔍 Checking database health...${NC}"
    
    if docker ps | grep -q $DB_CONTAINER; then
        echo "✅ Container is running"
    else
        echo "❌ Container is not running"
        exit 1
    fi
    
    if docker exec $DB_CONTAINER pg_isready -U $DB_USER -d $DB_NAME > /dev/null 2>&1; then
        echo "✅ Database is accepting connections"
    else
        echo "❌ Cannot connect to database"
        exit 1
    fi
    
    POSTGIS_VERSION=$(exec_sql "SELECT PostGIS_version();" | tail -n 3 | head -n 1 | awk '{print $1}')
    echo "✅ PostGIS version: $POSTGIS_VERSION"
    
    echo -e "${GREEN}✅ Database health check passed!${NC}"
}

# Open psql shell
open_shell() {
    docker exec -it $DB_CONTAINER psql -U $DB_USER -d $DB_NAME
}

# Main command handling
case "$1" in
    init) init_db ;;
    backup) backup_db ;;
    restore) restore_db "$2" ;;
    stats) stats ;;
    vacuum) vacuum_db ;;
    health) health_check ;;
    shell) open_shell ;;
    help|--help|-h|*) show_help ;;
esac
