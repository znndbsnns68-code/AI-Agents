"""Arabic Streamlit dashboard for the four AI agents."""
import logging
import uuid

import streamlit as st
from google import genai

from config import GEMINI_MODEL, get_api_key
from gemini_resilience import friendly_error_message, generate_content, redact_error_detail
from agent import run_agent
from search_agent import search_agent
from coding_agent import coding_agent, execute_generated_code_if_requested
from analysis_agent import analysis_agent
from agents.registry import get_available_agents
from custom_agents_ui import render_custom_agents_page
from core.gemini_executor import GeminiAgentExecutor
from core.orchestrator import run_team
from execution_ui import render_execution_panel
from database.db import (
    configure_supabase,
    add_task_event, create_task, get_task_details, initialize_database,
    list_tasks, update_task_status,
)
from supabase_auth import render_auth_gate

logger = logging.getLogger(__name__)
st.set_page_config(
    page_title="AI-Agents | منصة الوكلاء",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Require a real Supabase account; the authenticated UUID owns all persistent rows.
supabase_client, authenticated_user = render_auth_gate()
configure_supabase(supabase_client)
initialize_database()

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"], [data-testid="stAppViewContainer"] {
    font-family: 'Cairo', sans-serif;
}
.stApp { direction: rtl; }
[data-testid="stSidebar"] { direction: rtl; }
[data-testid="stChatMessage"] { direction: rtl; text-align: right; }
.agent-card {
    border: 1px solid rgba(128,128,128,.25); border-radius: 16px;
    padding: 16px; min-height: 125px; background: rgba(128,128,128,.06);
}
.agent-icon { font-size: 27px; }
.agent-title { font-weight: 800; font-size: 17px; margin: 5px 0; }
.agent-desc { opacity: .78; font-size: 13px; }
.hero { padding: 18px 4px 8px; }
.hero h1 { font-size: 32px; font-weight: 800; margin-bottom: 2px; }
.hero p { opacity: .72; margin-top: 0; }
.stButton button { border-radius: 10px; }
</style>
""", unsafe_allow_html=True)

# Conversation state is per browser session; persistent records belong to the signed-in account.
if "messages" not in st.session_state:
    st.session_state.messages = []
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []
if "agent_history" not in st.session_state:
    st.session_state.agent_history = []
st.session_state.task_history_owner_id = authenticated_user.id

with st.sidebar:
    st.markdown("## 🤖 AI-Agents")
    st.caption(f"الحساب: {authenticated_user.email or authenticated_user.id}")
    if st.button("تسجيل الخروج", use_container_width=True):
        try:
            supabase_client.auth.sign_out()
        finally:
            st.session_state.pop("supabase_access_token", None)
            st.session_state.pop("supabase_refresh_token", None)
            st.rerun()
    st.caption("منصة موحدة لأربعة وكلاء ذكاء اصطناعي")
    mode = st.selectbox(
        "اختر طريقة العمل",
        ["تلقائي — اختر الوكيل المناسب", "المحادثة", "البحث", "البرمجة", "التحليل", "مركز الوكلاء", "فريق الوكلاء", "سجل المهام", "إنشاء وإدارة الوكلاء"],
        index=0,
    )
    selected_hub_agent_id = None
    selected_team_agent_ids = []
    if mode == "فريق الوكلاء":
        team_agents = get_available_agents(owner_id=st.session_state.task_history_owner_id)
        default_team_names = [agent.name for agent in team_agents if agent.agent_id in {"researcher", "analyst", "writer"}]
        selected_team_names = st.multiselect(
            "اختر أعضاء الفريق (بالترتيب)",
            [agent.name for agent in team_agents],
            default=default_team_names,
        )
        team_agents_by_name = {agent.name: agent for agent in team_agents}
        selected_team_agent_ids = [team_agents_by_name[name].agent_id for name in selected_team_names]
        st.caption("ينفّذ الفريق الوكلاء بالتتابع، وينقل مخرجات كل وكيل إلى الوكيل التالي.")
    if mode == "مركز الوكلاء":
        hub_agents = get_available_agents(owner_id=st.session_state.task_history_owner_id)
        selected_hub_agent_name = st.selectbox(
            "اختر الوكيل المتخصص",
            [agent.name for agent in hub_agents],
        )
        selected_hub_agent_id = next(
            agent.agent_id for agent in hub_agents
            if agent.name == selected_hub_agent_name
        )
    st.divider()
    st.markdown("### الوكلاء المتاحون")
    st.markdown("- 💬 **المحادثة:** الأسئلة العامة والحوار")
    st.markdown("- 🔎 **البحث:** معلومات الويب والمصادر")
    st.markdown("- 💻 **البرمجة:** كتابة وشرح وتصحيح الكود")
    st.markdown("- 🧠 **التحليل:** المقارنة والاستدلال المنظم")
    st.divider()
    if st.button("🧹 مسح المحادثة", use_container_width=True):
        st.session_state.messages = []
        st.session_state.chat_history = []
        st.session_state.agent_history = []
        st.rerun()
    st.caption(f"النموذج: {GEMINI_MODEL}")

st.markdown("""
<div class="hero">
  <h1>مساحة عمل الوكلاء الذكيين</h1>
  <p>اكتب طلبك، واختر الوكيل المناسب أو اترك المنسّق يختاره تلقائياً.</p>
</div>
""", unsafe_allow_html=True)

cols = st.columns(4)
cards = [
    ("💬", "المحادثة", "حوار عام وإجابات تفاعلية"),
    ("🔎", "البحث", "بحث ويب بمصادر وروابط مباشرة"),
    ("💻", "البرمجة", "مساعدة في بناء الشيفرات وتشغيل اختياري داخل عزل خارجي"),
    ("🧠", "التحليل", "تحليل ومقارنة واستنتاج"),
]
for col, (icon, title, desc) in zip(cols, cards):
    with col:
        st.markdown(
            f'<div class="agent-card"><div class="agent-icon">{icon}</div>'
            f'<div class="agent-title">{title}</div><div class="agent-desc">{desc}</div></div>',
            unsafe_allow_html=True,
        )

if mode == "البرمجة":
    render_execution_panel()

if mode == "إنشاء وإدارة الوكلاء":
    render_custom_agents_page(st.session_state.task_history_owner_id)
elif mode == "سجل المهام":
    st.markdown("### سجل المهام المحفوظة")
    saved_tasks = list_tasks(limit=100, owner_id=st.session_state.task_history_owner_id)
    if not saved_tasks:
        st.info("لا توجد مهام محفوظة حتى الآن. نفّذ مهمة من أحد الأوضاع لتظهر هنا.")
    else:
        task_labels = {
            item["task_id"]: (
                f'{item["created_at"]} — {item["title"][:75]} '
                f'— {item["status"]}'
            )
            for item in saved_tasks
        }
        selected_task_id = st.selectbox(
            "اختر مهمة لمراجعة تفاصيلها",
            options=[item["task_id"] for item in saved_tasks],
            format_func=lambda task_id: task_labels[task_id],
        )
        selected_task = get_task_details(selected_task_id, owner_id=st.session_state.task_history_owner_id)
        if selected_task:
            status_labels = {
                "success": "ناجحة",
                "partial": "ناجحة جزئياً",
                "failed": "فاشلة",
                "running": "قيد التنفيذ",
            }
            st.caption(
                f'الحالة: {status_labels.get(selected_task["status"], selected_task["status"])} '
                f'• تاريخ الإنشاء: {selected_task["created_at"]}'
            )
            st.markdown("**المهمة الأصلية**")
            st.write(selected_task["title"])
            if not selected_task["events"]:
                st.info("لم تُسجّل نتائج لهذه المهمة بعد.")
            for index, event in enumerate(selected_task["events"], start=1):
                event_title = event["agent_id"] or "النظام"
                event_status = "نجح" if event["status"] == "success" else "تعذّر"
                with st.expander(f'{index}. {event_title} — {event_status}', expanded=index == len(selected_task["events"])):
                    if event.get("content"):
                        st.markdown(event["content"])
                    if event.get("error"):
                        st.error(event["error"])
                    st.caption(event["created_at"])
else:
    st.markdown("### المحادثة")
    for item in st.session_state.messages:
        with st.chat_message(item["role"]):
            st.markdown(item["content"])
            if item.get("agent"):
                st.caption(f"الوكيل المستخدم: {item['agent']}")

    prompt = st.chat_input("اكتب سؤالك أو المهمة التي تريد تنفيذها...")
    if prompt:
        task_id = uuid.uuid4().hex
        create_task(task_id, prompt, owner_id=st.session_state.task_history_owner_id)
        team_results = []
        task_events_saved = False
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        try:
            with st.chat_message("assistant"):
                with st.spinner("الوكلاء يعملون على طلبك..."):
                    sources = []
                    if mode == "فريق الوكلاء":
                        if not selected_team_agent_ids:
                            raise ValueError("اختر وكيلاً واحداً على الأقل لتكوين الفريق.")
                        team_agents_by_id = {agent.agent_id: agent for agent in get_available_agents(owner_id=st.session_state.task_history_owner_id)}
                        selected_team_agents = [team_agents_by_id[agent_id] for agent_id in selected_team_agent_ids]
                        team_results = run_team(prompt, selected_team_agents, GeminiAgentExecutor())
                        team_sections = []
                        for team_agent, team_result in zip(selected_team_agents, team_results):
                            if team_result.succeeded:
                                team_sections.append("### " + team_agent.name + "\n\n" + team_result.content)
                            else:
                                team_sections.append("### " + team_agent.name + "\n\nتعذّر على هذا الوكيل إكمال المهمة: " + (team_result.error or "خطأ غير محدد"))
                        answer = "\n\n---\n\n".join(team_sections)
                        if not any(result.succeeded for result in team_results):
                            raise RuntimeError("لم يتمكن أي وكيل في الفريق من إكمال المهمة.")
                        used_agent = "فريق الوكلاء: " + "، ".join(agent.name for agent in selected_team_agents)
                    elif mode == "مركز الوكلاء":
                        selected_agent = next(
                            (agent for agent in get_available_agents(owner_id=st.session_state.task_history_owner_id)
                             if agent.agent_id == selected_hub_agent_id),
                            None,
                        )
                        if selected_agent is None:
                            raise RuntimeError("الوكيل المحدد غير موجود في السجل.")
                        team_results = run_team(
                            prompt,
                            [selected_agent],
                            GeminiAgentExecutor(),
                        )
                        agent_result = team_results[0]
                        if not agent_result.succeeded:
                            raise RuntimeError(agent_result.error or "تعذر تنفيذ الوكيل.")
                        answer = agent_result.content
                        used_agent = selected_agent.name
                    elif mode == "تلقائي — اختر الوكيل المناسب":
                        answer = run_agent(prompt, history=st.session_state.agent_history)
                        used_agent = "المنسّق التلقائي"
                    elif mode == "البحث":
                        result = search_agent(prompt)
                        answer = result.get("answer", "لم يتم العثور على إجابة.")
                        sources = result.get("sources", [])
                        search_error = result.get("error")
                        used_agent = "البحث"
                    elif mode == "البرمجة":
                        answer = coding_agent(prompt)
                        used_agent = "البرمجة"
                        execution_result = execute_generated_code_if_requested(prompt, answer)
                    elif mode == "التحليل":
                        answer = analysis_agent(prompt)
                        used_agent = "التحليل"
                    else:
                        client = genai.Client(api_key=get_api_key())
                        contents = list(st.session_state.chat_history[-20:])
                        contents.append({"role": "user", "parts": [{"text": prompt}]})
                        response = generate_content(client,
                            model=GEMINI_MODEL,
                            contents=contents,
                        )
                        answer = response.text or "لم أتمكن من إنشاء إجابة."
                        st.session_state.chat_history.extend([
                            {"role": "user", "parts": [{"text": prompt}]},
                            {"role": "model", "parts": [{"text": answer}]},
                        ])
                        used_agent = "المحادثة"

                if mode in {"فريق الوكلاء", "مركز الوكلاء"}:
                    for saved_result in team_results:
                        add_task_event(
                            task_id, saved_result.agent_id, saved_result.status,
                            content=saved_result.content or None, error=saved_result.error,
                        )
                    task_events_saved = True
                    task_status = (
                        "success" if all(item.succeeded for item in team_results)
                        else "partial" if any(item.succeeded for item in team_results)
                        else "failed"
                    )
                else:
                    add_task_event(task_id, None, "success", content=answer)
                    task_events_saved = True
                    task_status = "success"
                update_task_status(task_id, task_status)
                st.markdown(answer)
                if mode == "البرمجة" and execution_result is not None:
                    if execution_result.get("status") == "no_python_code":
                        st.warning("طلبت تشغيل الكود، لكن الوكيل لم يُرجع كتلة Python مستقلة قابلة للتشغيل.")
                    elif execution_result.get("status") == "ambiguous_python_blocks":
                        st.warning("أعاد الوكيل أكثر من كتلة Python؛ لم نشغّل أيّاً منها لتجنب تنفيذ كتلة غير مقصودة.")
                    elif execution_result.get("status") == "agent_managed_sandbox_code":
                        st.warning("أعاد الوكيل كوداً يحاول إدارة Daytona بنفسه؛ لم ننفّذه. يجب أن يقدّم كود المهمة فقط ليشغّله التطبيق عبر Daytona.")
                    else:
                        st.success("تم تنفيذ كود الوكيل داخل بيئة Daytona.")
                        st.caption(f"معرّف بيئة Daytona: {execution_result.get('sandbox_id', 'غير متاح')}")
                        if execution_result.get("cleanup_status") == "success":
                            st.caption("تم إغلاق بيئة Daytona بنجاح.")
                        elif execution_result.get("cleanup_status") == "failed":
                            st.warning("تعذر تأكيد إغلاق بيئة Daytona؛ راجع سجلات التطبيق.")
                        if execution_result.get("stdout"):
                            st.markdown("**مخرجات التنفيذ**")
                            st.code(execution_result["stdout"], language="text")
                        if execution_result.get("stderr"):
                            st.warning("رسائل الخطأ القياسية:")
                            st.code(execution_result["stderr"], language="text")
                if sources:
                    with st.expander("المصادر التي أعادها البحث"):
                        for source in sources:
                            st.markdown(f"- {source}")
                if mode == "البحث" and search_error:
                    st.warning("تعذر إكمال البحث. هذه تفاصيل تقنية منقّحة للمساعدة في التشخيص:")
                    st.code(search_error, language="text")
                st.caption(f"الوكيل المستخدم: {used_agent}")
            st.session_state.messages.append({
                "role": "assistant", "content": answer, "agent": used_agent
            })
        except Exception as exc:
            if not task_events_saved:
                if team_results:
                    for saved_result in team_results:
                        add_task_event(
                            task_id, saved_result.agent_id, saved_result.status,
                            content=saved_result.content or None, error=saved_result.error,
                        )
                add_task_event(task_id, None, "error", error=friendly_error_message(exc))
            update_task_status(task_id, "failed")
            # Keep credentials and stack traces out of the UI while showing a
            # redacted provider error that helps diagnose deployment issues.
            logger.exception("Agent request failed")
            safe_message = friendly_error_message(exc)
            detail = redact_error_detail(exc)
            with st.chat_message("assistant"):
                st.error(safe_message)
                st.caption(f"تفاصيل تقنية (بعد إخفاء البيانات الحساسة): {detail}")
            st.session_state.messages.append({
                "role": "assistant", "content": safe_message, "agent": "النظام"
            })
