#
# Dockerfile - part of https://github.com/katalyticIT/k8s-nop-webhook
#
# - builds an image with a small dummy admission webhook server
# - which always answers with "allowed: true"
# - useful for test, debugging, developping the stuff around a webhook
#
# The whole project was built around the requirements that
# - the webhook server has to be minimalistic,
# - uses a redhat based distribution
# - uses only components that can be installed from basic repos (no epel, no externals)
#

# Configure your build as needed using the following ARGs
ARG SRCIMG_REG=docker.io
ARG SRCIMG_ORG=redhat
ARG SRCIMG_IMG=ubi9
ARG SRCIMG_TAG=latest

FROM $SRCIMG_REG/$SRCIMG_ORG/$SRCIMG_IMG:$SRCIMG_TAG

# path to the certificates as used in the original deployment
ARG CERT_PATH=/etc/ktailor/certs

# dump the requests to logs as received from controlplane
ARG DUMP_REQS=false

# python settings, log unbuffered
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# run as root for setup
USER 0

# if using ubi-minimal, replace 'dnf' by 'microdnf'
RUN dnf install -y python3 && \
    dnf clean all

# copy application code to /app
WORKDIR /app
COPY webhook.py /app/webhook.py

# write env/build-ARGs to /app/config.json (CERT_PATH, DUMP_REQS)
RUN python3 -c 'import json, os; json.dump({"cert_path": os.environ["CERT_PATH"], "dump_reqs": os.environ["DUMP_REQS"].strip().lower() in ("true", "1", "yes")}, open("/app/config.json", "w"))' && \
    chmod 555 /app /app/webhook.py && \
    chmod 444 /app/config.json

EXPOSE 8443

USER 1001

CMD ["python3", "/app/webhook.py"]

