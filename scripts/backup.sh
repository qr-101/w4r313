#!/bin/bash

# تحميل المتغيرات السرية من ملف البيئة
source /var/www/conflictradar/.env

# تحديد مسار النسخ الاحتياطي الآمن داخل بيئة العمليات
BACKUP_DIR="/var/www/conflictradar/backups"
DATE=$(date +"%Y%m%d_%H%M%S")

# إنشاء المجلد إذا لم يكن موجوداً
mkdir -p $BACKUP_DIR

echo "⏳ بدء عملية النسخ الاحتياطي في: $DATE"

# أخذ نسخة من قاعدة بيانات PostgreSQL الجغرافية
docker exec conflictradar_postgres pg_dump -U ${POSTGRES_USER} ${POSTGRES_DB} > $BACKUP_DIR/db_$DATE.sql

# حفظ بيانات الذاكرة المؤقتة Redis
docker exec conflictradar_redis redis-cli --pass ${REDIS_PASSWORD} SAVE
docker cp conflictradar_redis:/data/dump.rdb $BACKUP_DIR/redis_$DATE.rdb

# أخذ نسخة من مفاتيح التشفير
cp /var/www/conflictradar/.env $BACKUP_DIR/env_$DATE

# تنظيف الأرشيف: الاحتفاظ بآخر 7 أيام فقط لمنع امتلاء مساحة الخادم
find $BACKUP_DIR -type f -mtime +7 -delete

echo "✅ Backup completed successfully: $DATE"
