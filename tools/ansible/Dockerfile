FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends openssh-client ca-certificates curl \
    && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir ansible==14.6.0 ansible-core==2.21.6
COPY entrypoint.sh /usr/local/bin/ansible-entrypoint
RUN sed -i 's/\r$//' /usr/local/bin/ansible-entrypoint && chmod 0755 /usr/local/bin/ansible-entrypoint
WORKDIR /workspace/infra/ansible
ENTRYPOINT ["/usr/local/bin/ansible-entrypoint"]
CMD ["bash"]
