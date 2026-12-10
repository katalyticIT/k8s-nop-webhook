#!/bin/sh
set -e

# dummy admission webhook server
# - always answers with "allowed: true"
# - for testing/debugging

# create nginx tmp. paths
mkdir -p /tmp/nginx/client_temp \
         /tmp/nginx/proxy_temp \
         /tmp/nginx/fastcgi_temp \
         /tmp/nginx/uwsgi_temp \
         /tmp/nginx/scgi_temp

# start dummy webhook server
python3 -u /app/webhook.py &

# start nginx (handling TLS, logging etc.)
exec nginx -g "daemon off;"

