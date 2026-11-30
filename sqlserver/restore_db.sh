#!/usr/bin/env bash
set -euo pipefail
export SQLCMDPASSWORD="${MSSQL_SA_PASSWORD:-${SA_PASSWORD:?SA password is required}}"
sqlcmd=/opt/mssql-tools18/bin/sqlcmd
[[ -x "$sqlcmd" ]] || sqlcmd=/opt/mssql-tools/bin/sqlcmd
ready=false
for attempt in {1..60}; do
    if "$sqlcmd" -S localhost -U sa -C -b -Q 'SELECT 1' >/dev/null 2>&1; then
        ready=true
        break
    fi
    sleep 2
done
if [[ "$ready" != true ]]; then
    echo 'SQL Server was not ready within 120 seconds.' >&2
    exit 1
fi
# Preserve existing databases on rerun.
"$sqlcmd" -S localhost -U sa -C -b -Q "
IF DB_ID('AdventureWorks2014') IS NULL
BEGIN
    RESTORE DATABASE AdventureWorks2014 FROM DISK = '/tmp/AdventureWorks2014.bak'
    WITH MOVE 'AdventureWorks2014_Data' TO '/var/opt/mssql/data/AdventureWorks2014.mdf',
         MOVE 'AdventureWorks2014_Log' TO '/var/opt/mssql/data/AdventureWorks2014_log.ldf';
END;
IF NOT EXISTS (SELECT 1 FROM sys.sql_logins WHERE name = 'imrandbtnew')
    CREATE LOGIN imrandbtnew WITH PASSWORD = 'Imran@12345';
"
"$sqlcmd" -S localhost -U sa -C -b -d AdventureWorks2014 -Q "
IF NOT EXISTS (SELECT 1 FROM sys.database_principals WHERE name = 'imrandbtnew')
    CREATE USER imrandbtnew FOR LOGIN imrandbtnew;
ALTER ROLE db_owner ADD MEMBER imrandbtnew;
"
