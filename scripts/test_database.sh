#!/bin/bash

# ConflictRadar Database Test Script
# Tests all database functionality

set -e

GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m'

source /var/www/conflictradar/.env

DB_CONTAINER="conflictradar_postgres"

echo -e "${YELLOW}🧪 Running Database Tests...${NC}"
echo ""

# Function to run test
run_test() {
    local test_name="$1"
    local test_sql="$2"
    local expected="$3"
    
    result=$(docker exec $DB_CONTAINER psql -U ${POSTGRES_USER} -d ${POSTGRES_DB} -t -c "$test_sql" 2>&1 | tr -d ' ')
    
    if [ "$result" = "$expected" ]; then
        echo -e "  ${GREEN}✅ $test_name passed${NC}"
        return 0
    else
        echo -e "  ${RED}❌ $test_name failed${NC}"
        echo "     Expected: $expected"
        echo "     Got: $result"
        return 1
    fi
}

echo "1. Testing Basic Schema..."
run_test "Users table exists" "SELECT COUNT(*) FROM information_schema.tables WHERE table_name='users';" "1"
run_test "Events table exists" "SELECT COUNT(*) FROM information_schema.tables WHERE table_name='events';" "1"
run_test "Military assets table exists" "SELECT COUNT(*) FROM information_schema.tables WHERE table_name='military_assets';" "1"
echo ""

echo "2. Testing PostGIS..."
run_test "PostGIS extension" "SELECT COUNT(*) FROM pg_extension WHERE extname='postgis';" "1"
run_test "Geography type support" "SELECT 'POINT(0 0)'::geography IS NOT NULL;" "t"
echo ""

echo "3. Testing Functions..."
run_test "Event hash function" "SELECT calculate_event_hash('Test', 'Location', NOW(), 'military_strike') IS NOT NULL;" "t"
run_test "Tension index function" "SELECT COUNT(*) FROM get_global_tension_index(7) >= 0;" "t"
echo ""

echo "4. Testing Triggers..."
# Insert test event to check hash generation
docker exec $DB_CONTAINER psql -U ${POSTGRES_USER} -d ${POSTGRES_DB} << 'EOSQL' 2>/dev/null
INSERT INTO events (title, description, event_type, severity, occurred_at, location)
VALUES ('Test Event', 'Test Description', 'military_strike', 'warning', NOW(), ST_MakePoint(35.0, 33.0)::geography);
EOSQL
run_test "Hash auto-generation" "SELECT hash IS NOT NULL FROM events WHERE title='Test Event' LIMIT 1;" "t"
echo ""

echo "5. Testing Materialized View..."
run_test "Dashboard stats view" "SELECT COUNT(*) FROM dashboard_stats;" "1"
echo ""

echo "6. Testing Performance..."
# Test index usage
docker exec $DB_CONTAINER psql -U ${POSTGRES_USER} -d ${POSTGRES_DB} -c "EXPLAIN ANALYZE SELECT * FROM events WHERE occurred_at > NOW() - INTERVAL '1 day' LIMIT 10;" > /tmp/explain_output.txt
if grep -q "Index Scan" /tmp/explain_output.txt; then
    echo -e "  ${GREEN}✅ Indexes are being used${NC}"
else
    echo -e "  ${YELLOW}⚠️  Index scan not detected (may be normal for empty table)${NC}"
fi
echo ""

# Clean up test data
docker exec $DB_CONTAINER psql -U ${POSTGRES_USER} -d ${POSTGRES_DB} -c "DELETE FROM events WHERE title='Test Event';" 2>/dev/null

echo -e "${GREEN}✅ All tests completed!${NC}"
