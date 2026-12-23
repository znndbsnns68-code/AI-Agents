"""Streamlit UI for creating and managing user-defined agents."""
import uuid

import streamlit as st

from agents.base import AgentDefinition
from database.db import (
    delete_custom_agent,
    list_custom_agents,
    save_agent_definition,
)


def render_custom_agents_page(owner_id: str) -> None:
    """Render a no-code custom-agent builder and manager."""
    st.markdown("### إنشاء وكيل جديد")
    st.caption("أنشئ وكيلاً بتحديد اسمه ودوره وتعليماته. سيستخدم Gemini لتنفيذ مهامه.")

    with st.form("custom_agent_create_form", clear_on_submit=True):
        name = st.text_input("اسم الوكيل", placeholder="مثال: وكيل التسويق")
        role = st.selectbox(
            "التخصص",
            ["general", "research", "writing", "analysis", "planning",
             "business", "translation", "coding", "customer_support"],
            format_func=lambda value: {
                "general": "عام", "research": "بحث", "writing": "كتابة",
                "analysis": "تحليل", "planning": "تخطيط", "business": "أعمال",
                "translation": "ترجمة", "coding": "برمجة",
                "customer_support": "خدمة العملاء",
            }[value],
        )
        icon = st.selectbox("أيقونة الوكيل", ["🤖", "🔎", "✍️", "📊", "📋", "💼", "🌐", "💡"])
        description = st.text_input(
            "وصف مختصر", placeholder="ما المهمة الأساسية لهذا الوكيل؟"
        )
        instructions = st.text_area(
            "تعليمات الوكيل",
            placeholder="أنت وكيل متخصص في ... عند استلام مهمة، قم بـ ...",
            height=160,
        )
        submitted = st.form_submit_button("حفظ الوكيل", type="primary", use_container_width=True)

    if submitted:
        if not all(value.strip() for value in (name, description, instructions)):
            st.error("يرجى تعبئة الاسم والوصف والتعليمات.")
        else:
            agent = AgentDefinition(
                agent_id="custom_" + uuid.uuid4().hex,
                name=name.strip(),
                role=role,
                description=description.strip(),
                instructions=instructions.strip(),
                icon=icon,
                enabled=True,
                is_custom=True,
            )
            try:
                save_agent_definition(agent, owner_id=owner_id)
                st.success(f"تم حفظ الوكيل «{agent.name}». يمكنك تشغيله من مركز الوكلاء أو إضافته إلى فريق الوكلاء.")
                st.rerun()
            except Exception as exc:
                st.error(f"تعذر حفظ الوكيل: {exc}")

    st.divider()
    st.markdown("### وكلائي المحفوظون")
    agents = list_custom_agents(owner_id=owner_id)
    if not agents:
        st.info("لم تنشئ أي وكيل مخصص بعد. استخدم النموذج أعلاه لإنشاء أول وكيل.")
        return

    for agent in agents:
        with st.expander(f"{agent.icon} {agent.name}", expanded=False):
            st.write(agent.description)
            st.caption(f"التخصص: {agent.role}")
            st.markdown("**التعليمات**")
            st.write(agent.instructions)
            if st.button("حذف هذا الوكيل", key=f"delete_{agent.agent_id}"):
                if delete_custom_agent(agent.agent_id, owner_id=owner_id):
                    st.success("تم حذف الوكيل.")
                    st.rerun()
                else:
                    st.error("لم يتم العثور على الوكيل أو لا تملك صلاحية حذفه.")
