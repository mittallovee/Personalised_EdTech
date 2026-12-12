# The document sandbox's only door (ADR-0025). On the AWS server the database (RDS) and the files (S3)
# are not on the sandbox's internal network, so this small container, which sits on both sides, forwards
#   - TCP 5432 to the database, and
#   - HTTPS (a CONNECT proxy, port 8888) to this coaching bucket's S3 address and nothing else.
# It runs as nobody, with a read-only filesystem and no extra privileges (see compose.aws.yaml).
FROM alpine:3.25
RUN apk add --no-cache socat tinyproxy
COPY infra/docker/gate-entrypoint.sh /gate-entrypoint.sh
RUN chmod 555 /gate-entrypoint.sh
USER nobody
ENTRYPOINT ["/gate-entrypoint.sh"]
