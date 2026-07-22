import snowflake.connector
import config


def _get_connection():
    return snowflake.connector.connect(
        account=config.SNOWFLAKE_ACCOUNT,
        user=config.SNOWFLAKE_USER,
        password=config.SNOWFLAKE_PASSWORD,
        warehouse=config.SNOWFLAKE_WAREHOUSE,
        role=config.SNOWFLAKE_ROLE,
    )


def get_latest_failure(task_name: str = None, lookback_hours: int = None) -> dict | None:
    """
    Returns the most recent FAILED task run within the lookback window, or None
    if nothing failed. See design.md Stage 1 for the definition of "most recent".
    """
    task_name = task_name or config.TASK_NAME
    lookback_hours = lookback_hours or config.LOOKBACK_HOURS

    qualified_task = f"{config.TASK_SCHEMA}.{task_name}"

    query = f"""
        SELECT
            NAME AS task_name,
            STATE,
            ERROR_CODE,
            ERROR_MESSAGE,
            QUERY_TEXT AS failed_sql,
            SCHEDULED_TIME,
            COMPLETED_TIME,
            QUERY_TAG
        FROM TABLE(
            {config.TASK_DATABASE}.INFORMATION_SCHEMA.TASK_HISTORY(
                SCHEDULED_TIME_RANGE_START => DATEADD('hour', -{lookback_hours}, CURRENT_TIMESTAMP()),
                TASK_NAME => '{qualified_task}'
            )
        )
        WHERE STATE = 'FAILED'
        ORDER BY COMPLETED_TIME DESC
        LIMIT 1;
    """

    success_query = query.replace("WHERE STATE = 'FAILED'", "WHERE STATE = 'SUCCEEDED'")

    conn = _get_connection()
    try:
        cur = conn.cursor(snowflake.connector.DictCursor)
        cur.execute(query)
        failure_row = cur.fetchone()

        if failure_row is None:
            return None

        cur.execute(success_query)
        success_row = cur.fetchone()

        return {
            "task_name": failure_row["TASK_NAME"],
            "error_code": failure_row["ERROR_CODE"],
            "error_message": failure_row["ERROR_MESSAGE"],
            "failed_sql": failure_row["FAILED_SQL"],
            "scheduled_time": failure_row["SCHEDULED_TIME"],
            "completed_time": failure_row["COMPLETED_TIME"],
            "warehouse": config.SNOWFLAKE_WAREHOUSE,
            "last_success_time": success_row["COMPLETED_TIME"] if success_row else None,
        }
    finally:
        conn.close()
