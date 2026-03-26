#!/bin/bash

# Conflict Radar Database Performance Monitor

source /var/www/conflictradar/.env
DB_CONTAINER="conflictradar_postgres"

echo "📊 Database Performance Monitor - $(date)"
echo "=========================================="
echo ""

# Active connections
echo "🔌 Active Connections:"
docker exec $DB_CONTAINER psql -U ${POSTGRES_USER} -d ${POSTGRES_DB} -c "
SELECT 
    COUNT(*) as total_connections,
    COUNT(*) FILTER (WHERE state = 'active') as active_queries,
    COUNT(*) FILTER (WHERE state = 'idle') as idle_connections
FROM pg_stat_activity
WHERE datname = '${POSTGRES_DB}';
" -t 2>/dev/null || echo "  Unable to fetch connection stats"
echo ""

# Table sizes
echo "📦 Largest Tables:"
docker exec $DB_CONTAINER psql -U ${POSTGRES_USER} -d ${POSTGRES_DB} -c "
SELECT 
    tablename,
    pg_size_pretty(pg_total_relation_size('public.'||tablename)) as size
FROM pg_tables
WHERE schemaname = 'public'
ORDER BY pg_total_relation_size('public.'||tablename) DESC
LIMIT 10;
" -t 2>/dev/null || echo "  Unable to fetch table sizes"
echo ""

# Database health
echo "💚 Health Summary:"
docker exec $DB_CONTAINER psql -U ${POSTGRES_USER} -d ${POSTGRES_DB} -c "
SELECT 
    CASE 
        WHEN pg_is_in_recovery() THEN '⚠️ Standby mode'
        ELSE '✅ Primary (read-write)'
    END as replication_status,
    CASE 
        WHEN (SELECT COUNT(*) FROM pg_stat_activity WHERE state = 'active') > 50 THEN '⚠️ High load'
        ELSE '✅ Normal load'
    END as load_status;
" -t 2>/dev/null || echo "  Unable to fetch health status"
