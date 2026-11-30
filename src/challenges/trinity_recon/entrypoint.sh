#!/bin/sh
set -eu
umask 077

: "${FLAG:?Set FLAG for this instance}"
printf '%s\n' "$FLAG" > /home/trinity/flag.txt
chown root:trinity /home/trinity/flag.txt
chmod 440 /home/trinity/flag.txt
unset FLAG

cd /app
python provision.py
if [ ! -f /etc/ssh/ssh_host_ed25519_key ]; then
    ssh-keygen -q -t ed25519 -N '' -f /etc/ssh/ssh_host_ed25519_key
fi
/usr/sbin/sshd -t -f /etc/ssh/trinity_sshd_config
/usr/sbin/sshd -f /etc/ssh/trinity_sshd_config

gunicorn --workers 1 --user trinity-archive --group trinity-archive --bind 0.0.0.0:8081 archive:app &
exec gunicorn --workers 1 --user nobody --group nogroup --bind 0.0.0.0:8080 app:app
