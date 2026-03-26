#!/bin/bash

# Conflict Radar - Restore Script (W4R Operations)

set -e

if [ -z "$1" ]; then
    echo "❌ يرجى تحديد ملف النسخة الاحتياطية (.tar.gz)"
    echo "الاستخدام: ./scripts/restore.sh /path/to/backup_xxxx.tar.gz"
    exit 1
fi

BACKUP_FILE="$1"

if [ ! -f "$BACKUP_FILE" ]; then
    echo "❌ الملف غير موجود: $BACKUP_FILE"
    exit 1
fi

# تحميل متغيرات البيئة
source /var/www/conflictradar/.env

echo "=========================================="
echo "⚠️  تحذير استراتيجي: هذا سيقوم بحذف البيانات الحالية!"
echo "الملف المستهدف: $BACKUP_FILE"
echo "=========================================="
read -p "هل أنت متأكد من مسح البيانات الحالية والاستعادة؟ (اكتب yes للمتابعة): " confirm

if [ "$confirm" != "yes" ]; then
    echo "❌ تم الإلغاء بأمان."
    exit 1
fi

# إنشاء مجلد مؤقت للعملية
TEMP_DIR=$(mktemp -d)
echo "📁 إنشاء مسار مؤقت: $TEMP_DIR"

# فك ضغط الأرشيف
echo "📦 فك ضغط الأرشيف الشامل..."
tar -xzf "$BACKUP_FILE" -C "$TEMP_DIR"

# الوصول لمجلد البيانات الفعلي داخل الأرشيف
BACKUP_EXTRACT=$(find $TEMP_DIR -name "MANIFEST.txt" -type f | head -1 | xargs dirname)

echo ""
echo "📋 سجل النسخة الاحتياطية (Manifest):"
cat "$BACKUP_EXTRACT/MANIFEST.txt"

echo ""
echo "🔄 بدء عملية استعادة الأنظمة..."

# إيقاف الخدمات لضمان عدم حدوث تضارب بيانات
echo "⏹️ إيقاف خدمات Docker الحالية..."
docker-compose stop

# استعادة قاعدة البيانات الجغرافية PostgreSQL
echo "🗄️ استعادة قاعدة البيانات (PostgreSQL/PostGIS)..."
# تنظيف القاعدة الحالية أولاً
docker exec -i conflictradar_postgres psql -U ${POSTGRES_USER} -d ${POSTGRES_DB} -c "DROP SCHEMA public CASCADE; CREATE SCHEMA public;" 2>/dev/null || true
# حقن البيانات المستعادة
docker exec -i conflictradar_postgres pg_restore -U ${POSTGRES_USER} -d ${POSTGRES_DB} -c < "$BACKUP_EXTRACT/database.dump"

# استعادة بيانات الذاكرة اللحظية Redis
echo "💾 استعادة إحداثيات Redis..."
docker cp "$BACKUP_EXTRACT/redis_dump.rdb" conflictradar_redis:/data/dump.rdb
# إعادة تشغيل Redis لتحميل البيانات الجديدة
docker exec conflictradar_redis redis-cli -a ${REDIS_PASSWORD} SHUTDOWN SAVE 2>/dev/null || true
docker-compose restart redis

# إعادة تشغيل كافة الخدمات
echo "🚀 إعادة تشغيل غرفة العمليات بالكامل..."
docker-compose start

# تنظيف المخلفات المؤقتة
rm -rf "$TEMP_DIR"

echo ""
echo "=========================================="
echo "✅ عملية الاستعادة اكتملت بنجاح لغرفة W4R!"
echo "=========================================="
