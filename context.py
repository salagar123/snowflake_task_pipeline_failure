MAX_SQL_LENGTH = 2000


def build_context(record: dict) -> dict:
    """
    Shapes the raw Snowflake failure record into exactly what the prompt needs.
    No PII/business data ever reaches this point, since Stage 1 only queries
    metadata tables (TASK_HISTORY), never underlying business tables.
    """
    failed_sql = record.get("failed_sql") or ""
    truncated_sql = failed_sql[:MAX_SQL_LENGTH]
    was_truncated = len(failed_sql) > MAX_SQL_LENGTH

    return {
        "task_name": record["task_name"],
        "error_code": record.get("error_code"),
        "error_message": record.get("error_message"),
        "failed_sql": truncated_sql,
        "sql_was_truncated": was_truncated,
        "scheduled_time": str(record.get("scheduled_time")),
        "completed_time": str(record.get("completed_time")),
        "warehouse": record.get("warehouse"),
        "last_success_time": str(record.get("last_success_time"))
        if record.get("last_success_time")
        else None,
    }
