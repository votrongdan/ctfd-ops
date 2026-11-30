FROM python:3.10-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

RUN apt-get update && apt-get install -y --no-install-recommends openssh-server \
    && rm -rf /var/lib/apt/lists/* \
    && rm -f /etc/ssh/ssh_host_*
RUN mkdir -p /var/run/sshd
RUN pip install --no-cache-dir flask gunicorn

RUN useradd --system --user-group --no-create-home --shell /usr/sbin/nologin trinity-archive \
    && useradd --create-home --user-group --shell /bin/sh trinity \
    && install -d -o root -g trinity -m 0750 /home/trinity \
    && install -d -o root -g trinity-archive -m 2750 /srv/trinity-archive

WORKDIR /app
COPY src/ /app/
COPY sshd_config /etc/ssh/trinity_sshd_config
COPY trinity-result /usr/local/bin/trinity-result
COPY entrypoint.sh /entrypoint.sh
RUN chmod 0755 /entrypoint.sh /usr/local/bin/trinity-result

EXPOSE 8080 8081 22
ENTRYPOINT ["/entrypoint.sh"]
