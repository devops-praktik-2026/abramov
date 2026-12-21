#!/bin/sh
set -eu
mkdir -p /run/ansible-ssh
chmod 0700 /run/ansible-ssh
cp /run/key-source /run/ansible-ssh/id_ed25519
chmod 0600 /run/ansible-ssh/id_ed25519
export ANSIBLE_PRIVATE_KEY_FILE=/run/ansible-ssh/id_ed25519
exec "$@"
