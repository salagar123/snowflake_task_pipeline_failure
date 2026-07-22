import streamlit as st
import config
import retrieve
import context as context_module
import validate

st.set_page_config(page_title="Pipeline Failure Summarizer", page_icon="🔍")

st.title("🔍 Pipeline Failure Summarizer")
st.caption(
    f"Task: `{config.TASK_SCHEMA}.{config.TASK_NAME}`  ·  "
    f"Lookback: last {config.LOOKBACK_HOURS}h"
)

if st.button("Check for failures", type="primary"):
    try:
        config.validate_config()
    except EnvironmentError as e:
        st.error(str(e))
        st.stop()

    with st.spinner("Querying Snowflake task history..."):
        try:
            failure_record = retrieve.get_latest_failure()
        except Exception as e:
            st.error(f"Snowflake connection/query error: {e}")
            st.stop()

    if failure_record is None:
        st.success(f"No failure found in the last {config.LOOKBACK_HOURS} hour(s). ✅")
        st.stop()

    clean_context = context_module.build_context(failure_record)

    with st.spinner("Asking Claude to explain the failure..."):
        result = validate.validate_and_prepare(clean_context)

    st.subheader(f"Task: {failure_record['task_name']}")
    st.write(f"**Failed at:** {failure_record['completed_time']}")

    if result["status"] == "unvalidated":
        st.warning(
            "⚠️ Claude's response did not match the expected format after a "
            "retry. Showing raw output below — treat this as unverified."
        )
        st.code(result["raw_response"])
    else:
        confidence = result["confidence"]
        color = {"high": "🟢", "medium": "🟡", "low": "🔴"}[confidence]

        st.markdown(f"**Root cause:** {result['root_cause']}")
        st.markdown(f"**Evidence:** {result['evidence']}")
        st.markdown(f"**Suggested fix:** {result['suggested_fix']}")
        st.markdown(f"**Confidence:** {color} {confidence.capitalize()}")

    with st.expander("Raw failure record (from Snowflake)"):
        st.json(clean_context)
else:
    st.info("Click the button above to check the monitored task for recent failures.")
