FROM python:3.11-slim-bookworm AS backup
# Small ranges avoid long stalled transfers; no dependencies are installed in SQL Server.
COPY download_backup.py /tmp/download_backup.py
RUN python /tmp/download_backup.py

FROM mcr.microsoft.com/mssql/server:2019-latest
USER root
# Current SQL Server 2019 images include mssql-tools18.
COPY --from=backup --chown=mssql:root /tmp/AdventureWorks2014.bak /tmp/AdventureWorks2014.bak
COPY --chown=mssql:root restore_db.sh /tmp/restore_db.sh
RUN chmod 644 /tmp/AdventureWorks2014.bak && chmod +x /tmp/restore_db.sh
USER mssql
CMD ["/opt/mssql/bin/sqlservr"]
