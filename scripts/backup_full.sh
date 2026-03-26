#!/bin/bash

# W4R Operations Room - Full Backup Script
# Backs up database, Redis, and configuration

set -e

BACKUP_BASE="/var/www/conflictradar/backups/full_archive"
DATE=$(date +"%Y%m%d_%H%M%S")
BACKUP_DIR="$BACKUP_BASE/backup_$DATE"

source /var/www/conflictradar/.env

echo "=========================================="
echo "📦 بدء عملية النسخ الاحتياطي الكامل (W4R)"
echo "التاريخ: $DATE"
echo "=========================================="

# Create backup directory
mkdir -p $BACKUP_DIR

# 1. Backup PostgreSQL
echo ""
echo "🗄️  نسخ قاعدة البيانات PostgreSQL..."
docker exec conflictradar_postgres pg_dump -U ${POSTGRES_USER} -d ${POSTGRES_DB} -Fc > $BACKUP_DIR/database.dump
echo "✅ PostgreSQL backup completed"

# 2. Export schema separately
echo ""
echo "📝 تصدير هيكل قاعدة البيانات..."
docker exec conflictradar_postgres pg_dump -U ${POSTGRES_USER} -d ${POSTGRES_DB} --schema-only > $BACKUP_DIR/schema.sql
echo "✅ Schema exported"

# 3. Backup Redis
echo ""
echo "💾 نسخ إحداثيات Redis..."
docker exec conflictradar_redis redis-cli -a ${REDIS_PASSWORD} SAVE 2>/dev/null
docker cp conflictradar_redis:/data/dump.rdb $BACKUP_DIR/redis_dump.rdb
echo "✅ Redis backup completed"

# 4. Backup environment and configuration
echo ""
echo "⚙️  نسخ ملفات الإعدادات والبيئة..."
cp /var/www/conflictradar/.env $BACKUP_DIR/env.backup
cp /var/www/conflictradar/docker-compose.yml $BACKUP_DIR/docker-compose.yml.backup
echo "✅ Configuration backed up"

# 5. Create backup manifest (تم تصحيح جدول المستخدمين هنا)
echo ""
echo "📋 إنشاء سجل النسخ الاحتياطي..."
cat > $BACKUP_DIR/MANIFEST.txt << EOMANIFEST
Backup Date: $DATE
Server: $(hostname)
Database Size: $(docker exec conflictradar_postgres psql -U ${POSTGRES_USER} -d ${POSTGRES_DB} -t -c "SELECT pg_size_pretty(pg_database_size('${POSTGRES_DB}'));" 2>/dev/null | awk '{$1=$1};1')
Redis Size: $(ls -lh $BACKUP_DIR/redis_dump.rdb | awk '{print $5}')
User Count: $(docker exec conflictradar_postgres psql -U ${POSTGRES_USER} -d ${POSTGRES_DB} -t -c "SELECT COUNT(*) FROM users_clearance;" 2>/dev/null | tr -d ' ')
Event Count: $(docker exec conflictradar_postgres psql -U ${POSTGRES_USER} -d ${POSTGRES_DB} -t -c "SELECT COUNT(*) FROM events;" 2>/dev/null | tr -d ' ')
EOMANIFEST

echo "✅ Backup manifest created"

# 6. Compress backup
echo ""
echo "🗜️  ضغط النسخة الاحتياطية..."
cd $BACKUP_BASE
tar -czf backup_$DATE.tar.gz backup_$DATE/
rm -rf backup_$DATE/
echo "✅ Compressed backup created successfully"

# 7. Clean old backups (keep last 30 days)
echo ""
echo "🧹 تنظيف الأرشيف القديم (أكثر من 30 يوم)..."
find $BACKUP_BASE -name "backup_*.tar.gz" -mtime +30 -delete
echo "✅ Cleanup completed"

echo ""
echo "=========================================="
echo "✅ النسخ الاحتياطي الكامل اكتمل بنجاح!"
echo "📁 الموقع: $BACKUP_BASE/backup_$DATE.tar.gz"
echo "=========================================="
