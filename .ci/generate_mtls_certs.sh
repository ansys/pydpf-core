#!/usr/bin/env bash
# Generate a throwaway CA plus server/client certificates for local mTLS testing.
# Usage: generate_mtls_certs.sh <output_dir>
set -euo pipefail

CERTS_DIR="${1:-certs}"
mkdir -p "${CERTS_DIR}"
cd "${CERTS_DIR}"

# Prevent Git Bash on Windows from rewriting "/CN=..." subjects into paths.
export MSYS_NO_PATHCONV=1

EC_KEY_OPTS=(-newkey ec -pkeyopt ec_paramgen_curve:prime256v1)

openssl req -x509 "${EC_KEY_OPTS[@]}" -sha256 -days 7 -nodes \
    -keyout ca.key -out ca.crt -subj "/CN=PyDPF Test CA" \
    -addext "basicConstraints=critical,CA:TRUE" \
    -addext "keyUsage=critical,keyCertSign,cRLSign"

for name in server client; do
    if [ "${name}" = "server" ]; then usage="serverAuth"; else usage="clientAuth"; fi
    cat > "${name}.ext" <<EOF
basicConstraints=CA:FALSE
keyUsage=critical,digitalSignature
extendedKeyUsage=${usage}
subjectAltName=DNS:localhost,IP:127.0.0.1
EOF
    openssl req "${EC_KEY_OPTS[@]}" -nodes -keyout "${name}.key" -out "${name}.csr" -subj "/CN=localhost"
    openssl x509 -req -in "${name}.csr" -CA ca.crt -CAkey ca.key -CAcreateserial \
        -out "${name}.crt" -days 7 -sha256 -extfile "${name}.ext"
    rm "${name}.csr" "${name}.ext"
done

rm ca.key
