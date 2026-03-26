#!/bin/bash
cd /var/www/conflictradar
docker-compose ps
echo "📊 Container Status:"
docker stats --no-stream
