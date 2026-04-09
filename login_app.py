#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
潜水设备租赁系统 - 现代化 UI 版 (无冗余 Emoji + 表单提交按钮样式修复版)
"""

import streamlit as st
import json
import os
from datetime import datetime
from main2 import run_agent_system

# ====================== 页面配置 ======================
st.set_page_config(page_title="Diving Equipment Booking", layout="wide", initial_sidebar_state="expanded")

# ====================== 国际化语言包 ======================
i18n = {
    "en": {
        "sys_title": "Diving Equipment Booking System",
        "login": "Login",
        "register": "Register",
        "username": "Username",
        "password": "Password",
        "confirm_pwd": "Confirm Password",
        "email": "Email (Optional)",
        "login_btn": "Sign In",
        "reg_btn": "Create Account",
        "invalid_login": "Invalid username or password",
        "req_fields": "Username and password are required",
        "pwd_mismatch": "Passwords do not match",
        "user_exists": "Username already exists",
        "reg_success": "Registration successful! Please sign in.",
        "logged_in_as": "Current User",
        "logout": "Sign Out",
        "date_select": "Select Booking Date",
        "time_select": "Select Booking Time (UTC)",
        "health_data": "Health Data Entry",
        "sys_bp": "Systolic BP",
        "dia_bp": "Diastolic BP",
        "hr": "Heart Rate",
        "age": "Age",
        "med_history": "Medical History",
        "med_placeholder": "e.g., asthma, heart disease, hypertension, none...",
        "inventory": "Live Inventory Status",
        "oxy_tank": "Oxygen Tank",
        "suit": "Diving Suit",
        "flipper": "Flippers",
        "inv_warn": "Inventory is running low on this date.",
        "step1_btn": "Step 1: Evaluate Health & weather",
        "eval_report": "Evaluation Report",
        "overall_conf": "Overall Decision Confidence",
        "view_details": "View Detailed Reasoning Report",
        "agent_weather": "Weather Agent",
        "agent_health": "Health Agent",
        "agent_inventory": "Inventory Agent",
        "agent_coordinator": "Coordinator Agent",
        "conf": "Confidence",
        "dec_res": "Decision Result",
        "passed": "Passed",
        "failed": "Failed",
        "suggestion": "Suggestion",
        "reasoning": "Reasoning Process",
        "step2_warn": "Please note: Clicking 'Confirm Booking' will deduct 1 set of equipment.",
        "step2_btn": "Step 2: Confirm Booking",
        "cancel_btn": "Cancel & Start New",
        "booking_success": "Booking confirmed! Inventory has been updated.",
        "booking_failed": "Booking failed",
        "eval_failed_msg": "Evaluation did not pass. Please adjust your data or select another date.",
        "start_over": "Clear Report & Start Over"
    },
    "zh": {
        "sys_title": "潜水设备租赁系统",
        "login": "登录",
        "register": "注册",
        "username": "用户名",
        "password": "密码",
        "confirm_pwd": "确认密码",
        "email": "邮箱 (选填)",
        "login_btn": "登 录",
        "reg_btn": "创 建 账 号",
        "invalid_login": "用户名或密码错误",
        "req_fields": "请填写用户名和密码",
        "pwd_mismatch": "两次输入的密码不一致",
        "user_exists": "用户名已存在",
        "reg_success": "注册成功！请登录。",
        "logged_in_as": "当前用户",
        "logout": "退 出 登 录",
        "date_select": "选择预约日期",
        "time_select": "选择预约时间 (UTC)",
        "health_data": "健康数据录入",
        "sys_bp": "收缩压 (Systolic)",
        "dia_bp": "舒张压 (Diastolic)",
        "hr": "心率",
        "age": "年龄",
        "med_history": "既往病史",
        "med_placeholder": "例如：哮喘、心脏病、高血压、无...",
        "inventory": "实时库存状态",
        "oxy_tank": "氧气瓶",
        "suit": "潜水服",
        "flipper": "脚蹼",
        "inv_warn": "该日期库存不足，预约可能会失败。",
        "step1_btn": "第一步：获取智能评估与分析报告",
        "eval_report": "智能评估报告",
        "overall_conf": "综合决策置信度",
        "view_details": "查看详细推理报告",
        "agent_weather": "天气智能体",
        "agent_health": "健康智能体",
        "agent_inventory": "库存智能体",
        "agent_coordinator": "协调智能体",
        "conf": "置信度",
        "dec_res": "决策结果",
        "passed": "通过",
        "failed": "未通过",
        "suggestion": "建议",
        "reasoning": "推理过程",
        "step2_warn": "注意：点击“确认预约”将实际扣除库存。",
        "step2_btn": "第二步：确认预约 (执行扣减)",
        "cancel_btn": "取消并重新评估",
        "booking_success": "预约成功！库存已更新。",
        "booking_failed": "预约失败",
        "eval_failed_msg": "评估未通过。请调整健康数据或更换日期后重试。",
        "start_over": "清空并重试"
    }
}

# ====================== 状态初始化 ======================
if 'lang' not in st.session_state:
    st.session_state.lang = 'en'
if 'theme' not in st.session_state:
    st.session_state.theme = 'light'
if 'logged_in' not in st.session_state:
    st.session_state.logged_in = False
if 'current_user' not in st.session_state:
    st.session_state.current_user = None
if 'last_evaluation_result' not in st.session_state:
    st.session_state.last_evaluation_result = None
if 'last_evaluation_params' not in st.session_state:
    st.session_state.last_evaluation_params = None

def t(key):
    return i18n[st.session_state.lang].get(key, key)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
USERS_FILE = os.path.join(BASE_DIR, "data", "users.json")
INVENTORY_FILE = os.path.join(BASE_DIR, "data", "inventory.json")
WEATHER_CACHE_FILE = os.path.join(BASE_DIR, "data", "weather.json")

# ====================== 辅助函数：获取可用时间和天气数据 ======================
def get_available_times_for_date(date):
    """根据选中的日期，返回该日期所有可用的时间小时列表"""
    try:
        with open(WEATHER_CACHE_FILE, "r", encoding="utf-8") as f:
            cache_data = json.load(f)
        
        available_times = []
        for hour_data in cache_data.get('weather_data', {}).get('hours', []):
            hour_time = hour_data.get('time', '')
            if hour_time.startswith(date):
                # 提取时间部分 HH:MM:SS
                time_part = hour_time.split('T')[1].replace('+00:00', '')[:5]
                available_times.append({
                    "full_time": hour_time,
                    "display": time_part,
                    "data": hour_data
                })
        return available_times
    except Exception as e:
        return []

# ====================== 修复版 CSS ======================
def apply_custom_styles():
    if st.session_state.theme == 'light':
        bg_color = "#f8f9fc"
        panel_bg = "#ffffff"
        text_color = "#1a202c"
        sec_btn_text = "#000000"
        input_bg = "#ffffff"
        border_color = "#cbd5e1"
        primary_grad = "linear-gradient(135deg, #667eea 0%, #764ba2 100%)"
        shadow = "0 4px 20px rgba(0, 0, 0, 0.05)"
        hover_color = "#667eea"
    else:
        bg_color = "#121212"
        panel_bg = "#1e1e1e"
        text_color = "#f8fafc"
        sec_btn_text = "#ffffff"
        input_bg = "#2d3748"
        border_color = "#4a5568"
        primary_grad = "linear-gradient(135deg, #4b6cb7 0%, #182848 100%)"
        shadow = "0 4px 20px rgba(0, 0, 0, 0.4)"
        hover_color = "#89f7fe"

    css = f"""
    <style>
    .stApp, .stApp header, section[data-testid="stSidebar"] {{
        background-color: {bg_color} !important;
        color: {text_color} !important;
    }}
    
    .stApp p, .stApp span, .stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp h5, .stApp h6, 
    label, div[data-testid="stMetricValue"], div[data-testid="stMetricLabel"],
    button[data-baseweb="tab"] p, div[data-baseweb="select"] span {{
        color: {text_color} !important;
    }}

    div[data-testid="stForm"], div[data-testid="stExpander"] {{
        background-color: {panel_bg} !important;
        border-radius: 12px;
        box-shadow: {shadow};
        border: 1px solid {border_color};
        padding: 24px;
        transition: box-shadow 0.3s ease;
    }}
    
    div.stButton > button[kind="primary"], div[data-testid="stFormSubmitButton"] > button {{
        border-radius: 8px;
        border: none;
        background: {primary_grad} !important;
        color: #ffffff !important;
        font-weight: 600;
        transition: transform 0.2s;
    }}
    div.stButton > button[kind="primary"] p, div[data-testid="stFormSubmitButton"] > button p {{
        color: #ffffff !important;
    }}
    div.stButton > button[kind="primary"]:hover, div[data-testid="stFormSubmitButton"] > button:hover {{
        transform: translateY(-2px);
        box-shadow: 0 4px 12px rgba(0,0,0,0.2);
    }}

    button[kind="secondary"] {{
        background-color: {panel_bg} !important;
        border: 1px solid {border_color} !important;
        border-radius: 8px;
        transition: all 0.2s ease;
    }}
    button[kind="secondary"] p {{
        color: {sec_btn_text} !important; 
        font-weight: 500;
    }}
    button[kind="secondary"]:hover {{
        border-color: {hover_color} !important;
    }}
    button[kind="secondary"]:hover p {{
        color: {hover_color} !important;
    }}

    .stTextInput>div>div>input, .stNumberInput>div>div>input, .stTextArea>div>div>textarea,
    div[data-baseweb="select"] > div {{
        background-color: {input_bg} !important;
        color: {text_color} !important;
        border-radius: 8px;
        border: 1px solid {border_color} !important;
    }}
    
    ul[role="listbox"], ul[role="listbox"] li {{
        background-color: {input_bg} !important;
        color: {text_color} !important;
    }}
    ul[role="listbox"] li:hover {{
        background-color: rgba(100, 100, 100, 0.2) !important;
    }}
    </style>
    """
    st.markdown(css, unsafe_allow_html=True)

def toggle_language():
    st.session_state.lang = 'zh' if st.session_state.lang == 'en' else 'en'

def toggle_theme():
    st.session_state.theme = 'dark' if st.session_state.theme == 'light' else 'light'

# ====================== 辅助数据函数 ======================
def load_users():
    try:
        with open(USERS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return {}

def save_users(users):
    os.makedirs(os.path.dirname(USERS_FILE), exist_ok=True)
    with open(USERS_FILE, "w", encoding="utf-8") as f:
        json.dump(users, f, indent=2, ensure_ascii=False)

def top_right_controls():
    col1, col2, col3, col4 = st.columns([7, 1, 1, 1])
    theme_text = "Dark Mode" if st.session_state.theme == 'light' else "Light Mode"
    lang_text = "中文" if st.session_state.lang == 'en' else "EN"
    
    with col3:
        st.button(theme_text, on_click=toggle_theme, use_container_width=True)
    with col4:
        st.button(lang_text, on_click=toggle_language, use_container_width=True)

# ====================== 登录模块 ======================
def show_login():
    apply_custom_styles()
    top_right_controls()
    
    st.markdown(f"<h1 style='text-align: center; margin-bottom: 2rem;'>{t('sys_title')}</h1>", unsafe_allow_html=True)
    
    col_l, col_m, col_r = st.columns([1, 2, 1])
    with col_m:
        tab1, tab2 = st.tabs([t("login"), t("register")])
        with tab1:
            with st.form("login_form"):
                username = st.text_input(t("username"))
                password = st.text_input(t("password"), type="password")
                submitted = st.form_submit_button(t("login_btn"), use_container_width=True)
                if submitted:
                    users = load_users()
                    if username in users and users[username]["password"] == password:
                        st.session_state.logged_in = True
                        st.session_state.current_user = username
                        st.rerun()
                    else:
                        st.error(f"❌ {t('invalid_login')}")
        with tab2:
            with st.form("register_form"):
                new_user = st.text_input(t("username"))
                new_pwd = st.text_input(t("password"), type="password")
                conf_pwd = st.text_input(t("confirm_pwd"), type="password")
                email = st.text_input(t("email"))
                reg_submitted = st.form_submit_button(t("reg_btn"), use_container_width=True)
                if reg_submitted:
                    if not new_user or not new_pwd:
                        st.error(f"❌ {t('req_fields')}")
                    elif new_pwd != conf_pwd:
                        st.error(f"❌ {t('pwd_mismatch')}")
                    else:
                        users = load_users()
                        if new_user in users:
                            st.error(f"❌ {t('user_exists')}")
                        else:
                            users[new_user] = {"password": new_pwd, "email": email}
                            save_users(users)
                            st.success(f"✅ {t('reg_success')}")

# ====================== 主界面 ======================
def show_main():
    apply_custom_styles()
    top_right_controls()
    
    with st.sidebar:
        st.markdown(f"<div style='opacity:0.7'>{t('logged_in_as')}:</div> <div style='font-size:1.2rem; font-weight:bold; margin-bottom:1rem;'>{st.session_state.current_user}</div>", unsafe_allow_html=True)
        if st.button(t("logout"), use_container_width=True):
            st.session_state.logged_in = False
            st.session_state.current_user = None
            st.session_state.last_evaluation_result = None
            st.session_state.last_evaluation_params = None
            st.rerun()
        st.divider()
        st.caption("System v1.0")

    st.markdown(f"<h2>{t('sys_title')}</h2>", unsafe_allow_html=True)
    st.markdown("<br>", unsafe_allow_html=True)
    
    # 日期选择
    # col_date, col_time = st.columns(2)
    # with col_date:
    #     date = st.selectbox(t("date_select"), ["2026-04-02", "2026-04-03", "2026-04-04", "2026-04-05", "2026-04-06", "2026-04-07", "2026-04-08", "2026-04-09"])
 
        # 获取可用日期（从 weather.json 动态读取）
    def get_available_dates():
        try:
            with open(WEATHER_CACHE_FILE, "r", encoding="utf-8") as f:
                cache_data = json.load(f)
            dates = set()
            for hour_data in cache_data.get('weather_data', {}).get('hours', []):
                time_str = hour_data.get('time', '')
                if time_str:
                    dates.add(time_str[:10])
            return sorted(list(dates))
        except Exception:
            # 如果读取失败，返回默认的4月14日-20日
            return ["2026-04-14", "2026-04-15", "2026-04-16", "2026-04-17", "2026-04-18", "2026-04-19", "2026-04-20"]
    
    col_date, col_time = st.columns(2)
    with col_date:
        available_dates = get_available_dates()
        date = st.selectbox(t("date_select"), available_dates)

    # 时间选择 - 根据日期动态加载
    with col_time:
        available_times = get_available_times_for_date(date)
        if available_times:
            time_options = {item["display"]: item["full_time"] for item in available_times}
            selected_display = st.selectbox(t("time_select"), list(time_options.keys()))
            selected_time = time_options[selected_display]
        else:
            st.warning("No available time slots for this date")
            selected_time = None
    
    st.markdown(f"<h4>{t('health_data')}</h4>", unsafe_allow_html=True)
    col_h1, col_h2, col_h3 = st.columns(3)
    with col_h1:
        systolic_bp = st.number_input(t("sys_bp"), 50, 250, 120)
        age = st.number_input(t("age"), 10, 100, 30)
    with col_h2:
        diastolic_bp = st.number_input(t("dia_bp"), 30, 150, 80)
        medical_history = st.text_input(t("med_history"), placeholder=t("med_placeholder"))
    with col_h3:
        heart_rate = st.number_input(t("hr"), 30, 200, 70)
    
    st.markdown(f"<h4>{t('inventory')}</h4>", unsafe_allow_html=True)
    try:
        with open(INVENTORY_FILE, "r", encoding="utf-8") as f:
            inv_data = json.load(f)
        if date in inv_data:
            inv = inv_data[date]
            col_a, col_b, col_c = st.columns(3)
            col_a.metric(t("oxy_tank"), inv.get("oxygen_tank", 0))
            col_b.metric(t("suit"), inv.get("suit", 0))
            col_c.metric(t("flipper"), inv.get("flipper", 0))
            if not inv.get("available", True):
                st.warning(t("inv_warn"))
    except Exception:
        pass
        
    st.markdown("<br>", unsafe_allow_html=True)
    
    if st.button(t("step1_btn"), type="secondary", use_container_width=True):
        if selected_time is None:
            st.error("Please select a valid time slot")
        else:
            with st.spinner("Processing..."):
                res = run_agent_system(
                    user_id=st.session_state.current_user, 
                    date=date,
                    time_slot=selected_time,
                    systolic_bp=systolic_bp, 
                    diastolic_bp=diastolic_bp,
                    heart_rate=heart_rate, 
                    age=age, 
                    medical_history=medical_history,
                    should_deduct=False
                )
            st.session_state.last_evaluation_result = res
            st.session_state.last_evaluation_params = {
                "user_id": st.session_state.current_user, 
                "date": date,
                "time_slot": selected_time,
                "systolic_bp": systolic_bp, 
                "diastolic_bp": diastolic_bp,
                "heart_rate": heart_rate, 
                "age": age, 
                "medical_history": medical_history
            }
            st.rerun()

    if st.session_state.last_evaluation_result is not None:
        res = st.session_state.last_evaluation_result
        st.markdown("---")
        st.markdown(f"<h3>{t('eval_report')}</h3>", unsafe_allow_html=True)
        
        if res['final_result']:
            st.success(f"✅ {res['final_suggestion']}")
        else:
            st.error(f"❌ {res['final_suggestion']}")
            
        st.markdown(f"**{t('overall_conf')}**: {res['final_confidence']:.2f}/1.0")
        
        with st.expander(t('view_details'), expanded=False):
            agent_tabs = st.tabs([t("agent_weather"), t("agent_health"), t("agent_inventory"), t("agent_coordinator")])
            agent_keys = ["Weather_Evaluation_Agent", "Health_Evaluation_Agent", "Equipment_Inventory_Agent", "Decision_Coordinator_Agent"]
            
            for i, (tab, key) in enumerate(zip(agent_tabs, agent_keys)):
                with tab:
                    if key in res.get("agent_details", {}):
                        report = res["agent_details"][key]
                        st.write(f"**{t('conf')}**: {report['confidence']}/1.0")
                        res_str = "✅ Passed" if report['result'] else "❌ Failed"
                        st.write(f"**{t('dec_res')}**: {res_str}")
                        st.write(f"**{t('suggestion')}**: {report['suggestion']}")
                        st.markdown(f"**{t('reasoning')}**:")
                        for step in report.get("reasoning", []):
                            st.write(f"- {step}")

        if res['final_result']:
            st.info(t('step2_warn'))
            col_confirm, col_cancel = st.columns(2)
            with col_confirm:
                if st.button(f"✅ {t('step2_btn')}", type="primary", use_container_width=True):
                    with st.spinner("Processing booking..."):
                        params = st.session_state.last_evaluation_params
                        booking_res = run_agent_system(
                            user_id=params["user_id"], 
                            date=params["date"],
                            time_slot=params["time_slot"],
                            systolic_bp=params["systolic_bp"], 
                            diastolic_bp=params["diastolic_bp"],
                            heart_rate=params["heart_rate"], 
                            age=params["age"], 
                            medical_history=params["medical_history"],
                            should_deduct=True 
                        )
                    if booking_res.get('inventory_updated'):
                        st.success(f"✅ {t('booking_success')}\n\n{booking_res.get('inventory_update_message', '')}")
                        st.session_state.last_evaluation_result = None
                    else:
                        st.error(f"❌ {t('booking_failed')}: {booking_res.get('inventory_update_message', 'Error')}")
            with col_cancel:
                if st.button(f"❌ {t('cancel_btn')}", type="secondary", use_container_width=True):
                    st.session_state.last_evaluation_result = None
                    st.rerun()
        else:
            st.warning(t("eval_failed_msg"))
            if st.button(f"❌ {t('start_over')}", type="secondary", use_container_width=True):
                st.session_state.last_evaluation_result = None
                st.rerun()

# ====================== 路由控制 ======================
if not st.session_state.logged_in:
    show_login()
else:
    show_main()