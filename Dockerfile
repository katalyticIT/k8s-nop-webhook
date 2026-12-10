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

#docker pull redhat/ubi9:latest-source

FROM $SRCIMG_REG/$SRCIMG_ORG/$SRCIMG_IMG:$SRCIMG_TAG

USER 0

# If your base image is ubi-minimal, then replace 'dnf' by 'microdnf'
ENV DNF=dnf

# install python
RUN $DNF install -y nginx python3  \
 && $DNF clean all

# copy files into image
WORKDIR /app
COPY nginx.conf    /etc/nginx/nginx.conf
COPY webhook.py    /app/webhook.py
COPY entrypoint.sh /app/entrypoint.sh

# create (tmp) folders, set file permissions
RUN chmod +x /app/entrypoint.sh && \
    mkdir -p /tmp/nginx /var/lib/nginx/tmp /var/log/nginx && \
    ln -sf /dev/stderr /var/log/nginx/error.log && \
    ln -sf /dev/stdout /var/log/nginx/access.log && \
    chgrp -R 0 /app /etc/nginx /var/lib/nginx /var/log/nginx /tmp/nginx && \
    chmod -R g=u /app /etc/nginx /var/lib/nginx /var/log/nginx /tmp/nginx

EXPOSE 8443

USER 1001

CMD ["/app/entrypoint.sh"]

