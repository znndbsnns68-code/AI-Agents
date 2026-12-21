"""Explicit, opt-in code execution panel for the programming agent."""
import streamlit as st

from src.execution.adapters import ExecutionDisabledError, ExecutionError
from src.execution.manager import get_execution_manager


def render_execution_panel():
    """Render a separate code editor; nothing runs until the user clicks Run."""
    st.markdown("#### تشغيل الكود داخل بيئة معزولة")
    manager = get_execution_manager()

    if manager.is_disabled:
        st.info(
            "التشغيل غير مفعّل بعد. أضف E2B_API_KEY إلى أسرار Streamlit "
            "لتفعيل بيئة العزل الخارجية. لن يتم تشغيل الكود على خادم التطبيق."
        )
        return

    source = st.text_area(
        "كود Python",
        height=220,
        placeholder="print('Hello from isolated sandbox')",
        key="sandbox_python_source",
    )
    timeout = st.slider(
        "الحد الأقصى لوقت التنفيذ (ثانية)",
        min_value=1,
        max_value=30,
        value=10,
        key="sandbox_python_timeout",
    )
    if st.button("تشغيل داخل Sandbox", type="primary", key="run_sandbox_code"):
        if not source.strip():
            st.warning("أدخل كود Python أولاً.")
            return
        try:
            with st.spinner("يتم إنشاء بيئة معزولة مؤقتة..."):
                result = manager.execute(
                    source, language="python", timeout_seconds=timeout
                )
            st.success("اكتمل التنفيذ داخل البيئة المعزولة.")
            if result.get("stdout"):
                st.code(result["stdout"], language="text")
            if result.get("stderr"):
                st.warning("رسائل الخطأ القياسية:")
                st.code(result["stderr"], language="text")
            if not result.get("stdout") and not result.get("stderr"):
                st.caption("انتهى التنفيذ دون مخرجات نصية.")
        except (ExecutionDisabledError, ExecutionError, ValueError) as exc:
            st.error(str(exc))
