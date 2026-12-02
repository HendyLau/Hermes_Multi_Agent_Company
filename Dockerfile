FROM nousresearch/hermes-agent:latest

RUN pip install --no-cache-dir pandas openpyxl xlsxwriter

COPY soul.md /opt/seed/soul.md
COPY templates/ /opt/seed/templates/
COPY shared/ /opt/seed/shared/
COPY divisions/ /opt/seed/divisions/
COPY companies/ /opt/seed/companies/
COPY entrypoint.sh /opt/entrypoint.sh

RUN chmod +x /opt/entrypoint.sh

CMD ["/opt/entrypoint.sh"]