# k8s-nop-webhook
NoOperation Mutating Admission Webhook for Testing/Debugging

## TL;DR
Dummy webhook server that always answers with "allowed:true". Useful
for testing, debugging, developing.

The original motivation was that we needed a dummy webhook as a “stand-in”
to develop scripts, processes, etc., related to the actual webhook.


![stand-in dummy admission webhook](img/Dummy-Admission-Webhook.jpeg)
