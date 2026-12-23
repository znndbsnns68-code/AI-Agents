"""Supabase email/password authentication for the Streamlit app."""
import streamlit as st
from supabase import create_client

def _secret(name, fallback=None):
    try:
        value = st.secrets.get(name, fallback)
    except Exception:
        value = fallback
    return value or fallback

def render_auth_gate():
    url = _secret("SUPABASE_URL")
    key = _secret("SUPABASE_ANON_KEY") or _secret("SUPABASE_PUBLISHABLE_KEY")
    if not url or not key:
        st.error("إعداد Supabase غير مكتمل. أضف SUPABASE_URL وSUPABASE_ANON_KEY في Streamlit Secrets.")
        st.stop()
    client = create_client(url, key)
    access = st.session_state.get("supabase_access_token")
    refresh = st.session_state.get("supabase_refresh_token")
    if access and refresh:
        try:
            session = client.auth.set_session(access, refresh)
            user = client.auth.get_user().user
            if user:
                if session and session.session:
                    st.session_state.supabase_access_token = session.session.access_token
                    st.session_state.supabase_refresh_token = session.session.refresh_token
                return client, user
        except Exception:
            st.session_state.pop("supabase_access_token", None)
            st.session_state.pop("supabase_refresh_token", None)

    st.title("تسجيل الدخول — AI Agents Hub")
    login_tab, signup_tab = st.tabs(["تسجيل الدخول", "إنشاء حساب"])
    with login_tab:
        with st.form("supabase_login_form"):
            email = st.text_input("البريد الإلكتروني", key="login_email")
            password = st.text_input("كلمة المرور", type="password", key="login_password")
            submitted = st.form_submit_button("دخول", type="primary", use_container_width=True)
        if submitted:
            try:
                result = client.auth.sign_in_with_password({"email": email.strip(), "password": password})
                st.session_state.supabase_access_token = result.session.access_token
                st.session_state.supabase_refresh_token = result.session.refresh_token
                st.rerun()
            except Exception:
                st.error("تعذر تسجيل الدخول. تحقق من البريد وكلمة المرور، أو أكمل تأكيد البريد الإلكتروني.")
    with signup_tab:
        with st.form("supabase_signup_form"):
            email = st.text_input("البريد الإلكتروني", key="signup_email")
            password = st.text_input("كلمة المرور", type="password", key="signup_password")
            confirm = st.text_input("تأكيد كلمة المرور", type="password", key="signup_confirm")
            submitted = st.form_submit_button("إنشاء حساب", use_container_width=True)
        if submitted:
            if len(password) < 8:
                st.error("استخدم كلمة مرور من 8 أحرف على الأقل.")
            elif password != confirm:
                st.error("كلمتا المرور غير متطابقتين.")
            else:
                try:
                    result = client.auth.sign_up({"email": email.strip(), "password": password})
                    if result.session:
                        st.session_state.supabase_access_token = result.session.access_token
                        st.session_state.supabase_refresh_token = result.session.refresh_token
                        st.rerun()
                    else:
                        st.success("تم إنشاء الحساب. افتح بريدك الإلكتروني لتأكيد الحساب، ثم سجّل الدخول.")
                except Exception:
                    st.error("تعذر إنشاء الحساب. تحقق من البريد أو حاول لاحقاً.")
    st.stop()
