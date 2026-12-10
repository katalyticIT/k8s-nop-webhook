#!/bin/sh
set -e

# dummy admission webhook server
# - always answers with "allowed: true"
# - for testing/debugging


# start dummy webhook server
python3 -u /app/webhook.py &

# start nginx (handling TLS, logging etc.)
exec nginx -g "daemon off;"

