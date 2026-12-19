-- Read-only health checks for a SQL database in Fabric (Azure SQL engine).
-- Every statement here is a SELECT against a system view. Nothing is changed, killed or created.
-- Run each block against each database and save its result as <database>/<name>.csv, where <name>
-- is the word after "-- check:" (running.csv, top_statements.csv, ...). summarize_health.py reads that layout.
-- A view can be missing or need a permission you do not have: record that in <database>/not_available.json
-- as {"<name>": "<the error>"} and carry on. Check the current documentation if a column name has changed.

-- check: running
-- What is executing now, who started it, and what is blocking it.
SELECT r.session_id, s.login_name, s.program_name, r.status,
       DATEDIFF(second, r.start_time, SYSUTCDATETIME()) AS elapsed_seconds,
       r.blocking_session_id, r.wait_type,
       SUBSTRING(t.text, r.statement_start_offset / 2 + 1,
                 (CASE WHEN r.statement_end_offset = -1 THEN DATALENGTH(t.text) ELSE r.statement_end_offset END - r.statement_start_offset) / 2 + 1) AS statement
FROM sys.dm_exec_requests AS r
JOIN sys.dm_exec_sessions AS s ON s.session_id = r.session_id
CROSS APPLY sys.dm_exec_sql_text(r.sql_handle) AS t
WHERE s.is_user_process = 1 AND r.session_id <> @@SPID
UNION ALL
-- Sessions that are idle but still hold an open transaction and block someone: the usual head blocker.
SELECT s.session_id, s.login_name, s.program_name, s.status,
       DATEDIFF(second, s.last_request_end_time, SYSUTCDATETIME()), 0, NULL, t.text
FROM sys.dm_exec_sessions AS s
JOIN sys.dm_exec_connections AS c ON c.session_id = s.session_id
CROSS APPLY sys.dm_exec_sql_text(c.most_recent_sql_handle) AS t
WHERE s.open_transaction_count > 0
  AND s.session_id IN (SELECT blocking_session_id FROM sys.dm_exec_requests WHERE blocking_session_id <> 0)
  AND s.session_id NOT IN (SELECT session_id FROM sys.dm_exec_requests);

-- check: top_statements
-- Where the time went in the last 24 hours: total duration, not the single slowest run.
SELECT TOP (20) q.query_id,
       SUM(rs.count_executions) AS executions_24h,
       SUM(rs.avg_duration * rs.count_executions) / NULLIF(SUM(rs.count_executions), 0) / 1000.0 AS avg_duration_ms,
       SUM(rs.avg_duration * rs.count_executions) / 1000000.0 AS total_duration_s_24h,
       SUM(rs.avg_logical_io_reads * rs.count_executions) / NULLIF(SUM(rs.count_executions), 0) AS avg_logical_reads,
       COUNT(DISTINCT p.plan_id) AS plan_count,
       MAX(qt.query_sql_text) AS statement
FROM sys.query_store_runtime_stats AS rs
JOIN sys.query_store_runtime_stats_interval AS i ON i.runtime_stats_interval_id = rs.runtime_stats_interval_id
JOIN sys.query_store_plan AS p ON p.plan_id = rs.plan_id
JOIN sys.query_store_query AS q ON q.query_id = p.query_id
JOIN sys.query_store_query_text AS qt ON qt.query_text_id = q.query_text_id
WHERE i.start_time >= DATEADD(hour, -24, SYSUTCDATETIME())
GROUP BY q.query_id
ORDER BY total_duration_s_24h DESC;

-- check: regressions
-- Queries with more than one plan in the last 14 days, one row per plan, to spot a plan that got slower.
SELECT q.query_id, p.plan_id, MIN(i.start_time) AS first_seen,
       SUM(rs.avg_duration * rs.count_executions) / NULLIF(SUM(rs.count_executions), 0) / 1000.0 AS avg_duration_ms,
       SUM(rs.count_executions) AS executions
FROM sys.query_store_runtime_stats AS rs
JOIN sys.query_store_runtime_stats_interval AS i ON i.runtime_stats_interval_id = rs.runtime_stats_interval_id
JOIN sys.query_store_plan AS p ON p.plan_id = rs.plan_id
JOIN sys.query_store_query AS q ON q.query_id = p.query_id
WHERE i.start_time >= DATEADD(day, -14, SYSUTCDATETIME())
  AND q.query_id IN (SELECT query_id FROM sys.query_store_plan GROUP BY query_id HAVING COUNT(*) > 1)
GROUP BY q.query_id, p.plan_id
ORDER BY q.query_id, first_seen;

-- check: resource_stats
-- Resource use against the database's limits. sys.dm_db_resource_stats keeps about an hour;
-- for the 24-hour row use the longer-history view your documentation names, if you can read it.
SELECT 'last_1h' AS window, AVG(avg_cpu_percent) AS avg_cpu_percent, MAX(avg_cpu_percent) AS max_cpu_percent,
       AVG(avg_data_io_percent) AS avg_data_io_percent, AVG(avg_log_write_percent) AS avg_log_write_percent,
       AVG(avg_memory_usage_percent) AS avg_memory_percent
FROM sys.dm_db_resource_stats;

-- check: waits
-- What queries mostly wait on.
SELECT TOP (10) wait_type, wait_time_ms / 1000 AS wait_time_s,
       CAST(100.0 * wait_time_ms / NULLIF(SUM(wait_time_ms) OVER (), 0) AS int) AS share_percent
FROM sys.dm_db_wait_stats
WHERE wait_time_ms > 0
ORDER BY wait_time_ms DESC;

-- check: storage
-- Space per table. growth_7d_percent needs a saved earlier run to compare with; leave it blank the first time.
SELECT s.name + '.' + t.name AS table_name,
       SUM(CASE WHEN ps.index_id IN (0, 1) THEN ps.row_count ELSE 0 END) AS rows,
       SUM(ps.used_page_count) * 8 / 1024 AS used_mb,
       SUM(ps.reserved_page_count - ps.used_page_count) * 8 / 1024 AS unused_mb,
       CAST(NULL AS int) AS growth_7d_percent
FROM sys.dm_db_partition_stats AS ps
JOIN sys.tables AS t ON t.object_id = ps.object_id
JOIN sys.schemas AS s ON s.schema_id = t.schema_id
GROUP BY s.name, t.name
ORDER BY used_mb DESC;

-- check: missing_indexes
-- Suggestions only. Compare with the existing indexes before recommending one.
SELECT OBJECT_SCHEMA_NAME(d.object_id) + '.' + OBJECT_NAME(d.object_id) AS table_name,
       d.equality_columns, d.inequality_columns, d.included_columns, gs.user_seeks, gs.avg_user_impact
FROM sys.dm_db_missing_index_details AS d
JOIN sys.dm_db_missing_index_groups AS g ON g.index_handle = d.index_handle
JOIN sys.dm_db_missing_index_group_stats AS gs ON gs.group_handle = g.index_group_handle
WHERE d.database_id = DB_ID()
ORDER BY gs.user_seeks * gs.avg_user_impact DESC;

-- check: index_usage
-- Indexes that are written to but never read cost every insert and help no query.
SELECT OBJECT_SCHEMA_NAME(i.object_id) + '.' + OBJECT_NAME(i.object_id) AS table_name, i.name AS index_name,
       ISNULL(u.user_seeks, 0) AS user_seeks, ISNULL(u.user_scans, 0) AS user_scans, ISNULL(u.user_updates, 0) AS user_updates
FROM sys.indexes AS i
LEFT JOIN sys.dm_db_index_usage_stats AS u ON u.object_id = i.object_id AND u.index_id = i.index_id AND u.database_id = DB_ID()
WHERE OBJECTPROPERTY(i.object_id, 'IsUserTable') = 1 AND i.index_id > 0
ORDER BY ISNULL(u.user_updates, 0) DESC;
