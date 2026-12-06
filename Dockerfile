
FROM nousresearch/hermes-agent:latest

RUN python3 -m pip install --no-cache-dir --break-system-packages pandas openpyxl xlsxwriter \
    || (apt-get update && apt-get install -y --no-install-recommends python3-pip python3-pandas python3-openpyxl python3-xlsxwriter && rm -rf /var/lib/apt/lists/*)

COPY soul.md /opt/seed/soul.md
COPY auth_guard.py /opt/seed/auth_guard.py
COPY agents_registry.json /opt/seed/agents_registry.json
COPY templates/ /opt/seed/templates/
COPY shared/ /opt/seed/shared/
COPY divisions/ /opt/seed/divisions/
COPY companies/ /opt/seed/companies/
COPY entrypoint.sh /opt/entrypoint.sh

RUN chmod +x /opt/entrypoint.sh

CMD ["/opt/entrypoint.sh"]
