#!/bin/bash
# Generates a local CA + server certificate for the Mosquitto TLS listener.
# For a home lab / demo only — use a real CA for anything beyond that.
set -e
mkdir -p certs
cd certs

openssl req -new -x509 -days 3650 -extensions v3_ca -keyout ca.key -out ca.crt -nodes \
    -subj "/CN=SecurityMeshCA"

openssl genrsa -out server.key 2048
openssl req -new -out server.csr -key server.key -subj "/CN=security-hub"
openssl x509 -req -in server.csr -CA ca.crt -CAkey ca.key -CAcreateserial \
    -out server.crt -days 3650

echo "Certs generated in $(pwd). Copy ca.crt/server.crt/server.key to /etc/mosquitto/certs/"
