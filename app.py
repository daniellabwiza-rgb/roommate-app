import streamlit as st
import pandas as pd
import numpy as np
import joblib
import json
import datetime
import html

# ============================================================================
# 1. PAGE CONFIGURATION & ROOMMATCH DESIGN SYSTEM
# ============================================================================
st.set_page_config(
    page_title="RoomMatch | Lifestyle Roommate Finder",
    page_icon="🏠",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Custom SVG Icon Library
ICONS = {
    "logo": '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#ffffff" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="m3 9 9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/><polyline points="9 22 9 12 15 12 15 22"/></svg>',
    "sun": '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#7c3aed" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="4"/><path d="M12 2v2"/><path d="M12 20v2"/><path d="m4.93 4.93 1.41 1.41"/><path d="m17.66 17.66 1.41 1.41"/><path d="M2 12h2"/><path d="M20 12h2"/><path d="m6.34 17.66-1.41 1.41"/><path d="m19.07 4.93-1.41 1.41"/></svg>',
    "wallet": '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#7c3aed" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M19 7V4a1 1 0 0 0-1-1H5a2 2 0 0 0 0 4h15a1 1 0 0 1 1 1v4h-3a2 2 0 0 0 0 4h3a1 1 0 0 0 1-1v-2a1 1 0 0 0-1-1"/><path d="M3 5v14a2 2 0 0 0 2 2h15a1 1 0 0 0 1-1v-4"/></svg>',
    "pin": '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="#64748b" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20 10c0 6-8 12-8 12s-8-6-8-12a8 8 0 0 1 16 0Z"/><circle cx="12" cy="10" r="3"/></svg>',
    "check": '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="#7c3aed" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"/></svg>',
    "check_green": '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#16a34a" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><path d="m9 12 2 2 4-4"/></svg>',
    "home_purple": '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#7c3aed" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="m3 9 9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/><polyline points="9 22 9 12 15 12 15 22"/></svg>',
    "clock_purple": '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#7c3aed" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>',
    "user_purple": '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#7c3aed" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M19 21v-2a4 4 0 0 0-4-4H9a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/></svg>',
    "message": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#7c3aed" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>',
    "bell": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#475569" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M6 8a6 6 0 0 1 12 0c0 7 3 9 3 9H3s3-2 3-9"/><path d="M10.3 21a1.94 1.94 0 0 0 3.4 0"/></svg>'
}

# ============================================================================
# 2. SHARED MULTI-USER STORE (ALLOWS SENDER & RECEIVER TO LOG IN & RESPOND)
# ============================================================================
@st.cache_resource
def get_shared_network_store():
    """
    Shared server-side store across sessions/logins so Student A can send a
    request, log out, log in as Student B (using Student B's user_id), accept
    the request, and exchange real messages.
    """
    return {
        "accounts": {},   # user_id -> {"password": str, "name": str, "profile": dict}
        "requests": [],   # list of {"id": str, "sender_id": str, "sender_name": str, "receiver_id": str, "receiver_name": str, "score": int, "location": str, "room": str, "status": "pending"|"accepted"|"declined", "created_at": str}
        "messages": {}    # request_id -> list of {"sender_id": str, "text": str, "time": str}
    }

shared_store = get_shared_network_store()

# Session state initialization
if "view" not in st.session_state:
    st.session_state.view = "home"  # "home" | "login" | "register" | "dashboard"
if "current_user_id" not in st.session_state:
    st.session_state.current_user_id = None
if "active_nav" not in st.session_state:
    st.session_state.active_nav = "Overview"
if "computed_matches" not in st.session_state:
    st.session_state.computed_matches = None
if "active_request_id" not in st.session_state:
    st.session_state.active_request_id = None
if "selected_interests_saved" not in st.session_state:
    st.session_state.selected_interests_saved = []
if "profile_inputs" not in st.session_state:
    st.session_state.profile_inputs = {
        "sleep_schedule": "early_bird",
        "wake_time": datetime.time(7, 30),
        "smoking": "non_smoker",
        "drinking": "non_drinker",
        "cleanliness": 4,
        "noise": 2,
        "guests": "rarely",
        "study_habit": "quiet",
        "budget_min": 5000,
        "budget_max": 15000,
        "own_gender": "female",
        "pref_gender": "any",
        "food_pref": "no_preference",
        "pets": "no_pets",
        "selected_interests": [],
        "location": "Kathmandu",
        "room_type": "any",
    }

# ============================================================================
# 3. GLOBAL STYLES (MATCHING REACT LANDING & DASHBOARD DESIGN)
# ============================================================================
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
        color: #1e293b;
    }

    header[data-testid="stHeader"] {
        background: transparent;
    }
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}

    .block-container {
        padding-top: 1.2rem !important;
        padding-bottom: 3rem !important;
        max-width: 1160px !important;
    }

    /* Dark Slate Sidebar (Shown when signed in) */
    section[data-testid="stSidebar"] {
        background-color: #0f172a !important;
        border-right: 1px solid #1e293b !important;
    }
    section[data-testid="stSidebar"] * {
        color: #f8fafc;
    }
    section[data-testid="stSidebar"] div.stButton > button {
        background-color: transparent !important;
        color: #94a3b8 !important;
        border: none !important;
        border-radius: 12px !important;
        text-align: left !important;
        justify-content: flex-start !important;
        font-weight: 600 !important;
        font-size: 0.88rem !important;
        padding: 0.6rem 0.9rem !important;
        box-shadow: none !important;
    }
    section[data-testid="stSidebar"] div.stButton > button:hover {
        background-color: #1e293b !important;
        color: #ffffff !important;
    }
    section[data-testid="stSidebar"] div.stButton > button[kind="primary"] {
        background-color: #1e293b !important;
        color: #ffffff !important;
        border-left: 3px solid #7c3aed !important;
    }

    /* Buttons */
    div.stButton > button[kind="primary"] {
        background-color: #7c3aed !important;
        color: #ffffff !important;
        border: none !important;
        border-radius: 14px !important;
        padding: 0.72rem 1.6rem !important;
        font-weight: 700 !important;
        font-size: 0.88rem !important;
        box-shadow: 0 6px 18px rgba(124, 58, 237, 0.25) !important;
        transition: all 0.2s ease !important;
    }
    div.stButton > button[kind="primary"]:hover {
        background-color: #6d28d9 !important;
        transform: translateY(-1px);
    }

    div.stButton > button[kind="secondary"] {
        background-color: #ffffff !important;
        color: #0f172a !important;
        border: 1px solid #e2e8f0 !important;
        border-radius: 14px !important;
        font-weight: 600 !important;
        font-size: 0.86rem !important;
        padding: 0.68rem 1.4rem !important;
        transition: all 0.2s ease !important;
    }
    div.stButton > button[kind="secondary"]:hover {
        background-color: #f8fafc !important;
        border-color: #cbd5e1 !important;
    }

    /* Card Containers */
    div[data-testid="stVerticalBlockBorderWrapper"] {
        background-color: #ffffff;
        border: 1px solid #e2e8f0 !important;
        border-radius: 22px !important;
        padding: 14px 18px !important;
        box-shadow: 0 2px 8px rgba(15, 23, 42, 0.03);
    }

    label[data-testid="stWidgetLabel"] p {
        font-size: 0.74rem !important;
        font-weight: 700 !important;
        text-transform: uppercase !important;
        letter-spacing: 0.04em !important;
        color: #334155 !important;
    }

    div[data-baseweb="select"] > div,
    div[data-baseweb="input"] > div {
        border-radius: 12px !important;
        border-color: #e2e8f0 !important;
        background-color: #ffffff !important;
    }

    /* Top Header Bar inside Dashboard */
    .rm-topbar {
        background-color: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 18px;
        padding: 14px 24px;
        display: flex;
        align-items: center;
        justify-content: space-between;
        margin-bottom: 24px;
        box-shadow: 0 1px 3px rgba(15, 23, 42, 0.03);
    }
    .rm-user-pill {
        display: inline-flex;
        align-items: center;
        gap: 8px;
        border: 1px solid #e2e8f0;
        background-color: #f8fafc;
        border-radius: 9999px;
        padding: 6px 14px;
        font-size: 0.78rem;
        font-weight: 700;
        color: #0f172a;
    }
    .rm-notif-pill {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        background-color: #f5f3ff;
        border: 1px solid #ddd6fe;
        color: #7c3aed;
        border-radius: 9999px;
        padding: 6px 13px;
        font-size: 0.75rem;
        font-weight: 700;
    }

    /* Overview KPI Cards */
    .rm-kpi-card {
        background-color: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 20px;
        padding: 20px;
        box-shadow: 0 2px 6px rgba(15, 23, 42, 0.02);
    }
    .rm-kpi-label {
        font-size: 0.76rem;
        font-weight: 600;
        color: #64748b;
    }
    .rm-kpi-val {
        font-size: 1.85rem;
        font-weight: 800;
        color: #0f172a;
        margin: 6px 0 2px 0;
        line-height: 1.1;
    }
    .rm-kpi-sub {
        font-size: 0.72rem;
        color: #94a3b8;
    }

    /* Dark Strength Card */
    .rm-strength-card {
        background-color: #0f172a;
        color: #ffffff;
        border-radius: 22px;
        padding: 24px 28px;
        margin-top: 20px;
        box-shadow: 0 10px 25px -8px rgba(15, 23, 42, 0.25);
    }
    .rm-progress-track {
        width: 100%;
        height: 8px;
        background-color: #1e293b;
        border-radius: 9999px;
        overflow: hidden;
        margin: 14px 0;
    }
    .rm-progress-fill {
        height: 100%;
        background-color: #7c3aed;
        border-radius: 9999px;
    }

    /* Match Cards */
    .rm-match-card {
        background-color: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 22px;
        padding: 22px 24px;
        margin-bottom: 12px;
        box-shadow: 0 2px 8px rgba(15, 23, 42, 0.03);
    }
    .rm-card-top {
        display: flex;
        justify-content: space-between;
        align-items: flex-start;
        gap: 16px;
        margin-bottom: 14px;
    }
    .rm-student-info {
        display: flex;
        align-items: center;
        gap: 14px;
    }
    .rm-avatar {
        width: 50px;
        height: 50px;
        border-radius: 9999px;
        background-color: #f3e8ff;
        color: #7c3aed;
        font-weight: 800;
        font-size: 0.95rem;
        display: flex;
        align-items: center;
        justify-content: center;
        flex-shrink: 0;
    }
    .rm-student-name {
        font-size: 1.05rem;
        font-weight: 800;
        color: #0f172a;
        display: flex;
        align-items: center;
        gap: 8px;
    }
    .rm-meta-pill {
        background-color: #f1f5f9;
        color: #475569;
        font-size: 0.68rem;
        font-weight: 700;
        padding: 2px 9px;
        border-radius: 9999px;
        text-transform: capitalize;
    }
    .rm-student-sub {
        font-size: 0.78rem;
        color: #64748b;
        margin-top: 3px;
        display: flex;
        align-items: center;
        gap: 6px;
    }
    .rm-score-box {
        text-align: right;
    }
    .rm-score-val {
        font-size: 1.65rem;
        font-weight: 800;
        color: #7c3aed;
        line-height: 1;
    }
    .rm-score-tag {
        font-size: 0.7rem;
        font-weight: 700;
        color: #7c3aed;
        margin-top: 4px;
    }
    .rm-tags-row {
        display: flex;
        flex-wrap: wrap;
        gap: 7px;
        margin-top: 8px;
    }
    .rm-tag-shared {
        background-color: #f5f3ff;
        color: #6d28d9;
        border: 1px solid #ede9fe;
        padding: 4px 11px;
        border-radius: 9999px;
        font-size: 0.74rem;
        font-weight: 600;
        display: inline-flex;
        align-items: center;
        gap: 5px;
    }
    .rm-tag-diff {
        background-color: #f8fafc;
        color: #64748b;
        border: 1px solid #e2e8f0;
        padding: 4px 11px;
        border-radius: 9999px;
        font-size: 0.74rem;
        font-weight: 500;
    }
    .rm-tag-interest {
        background-color: #eff6ff;
        color: #2563eb;
        border: 1px solid #dbeafe;
        padding: 4px 11px;
        border-radius: 9999px;
        font-size: 0.74rem;
        font-weight: 600;
    }

    /* Section Header inside Profile Cards */
    .rm-section-header {
        display: flex;
        align-items: center;
        gap: 10px;
        padding-bottom: 12px;
        margin-bottom: 14px;
        border-bottom: 1px solid #f1f5f9;
    }
    .rm-section-icon {
        width: 34px;
        height: 34px;
        border-radius: 10px;
        background-color: #f5f3ff;
        display: flex;
        align-items: center;
        justify-content: center;
    }
    .rm-section-title {
        font-size: 1rem;
        font-weight: 700;
        color: #0f172a;
        margin: 0;
    }

    /* Chat Bubbles */
    .rm-msg-row-me {
        display: flex;
        justify-content: flex-end;
        margin-bottom: 10px;
    }
    .rm-msg-row-them {
        display: flex;
        justify-content: flex-start;
        margin-bottom: 10px;
    }
    .rm-bubble-me {
        background-color: #7c3aed;
        color: #ffffff;
        padding: 10px 15px;
        border-radius: 16px 16px 4px 16px;
        max-width: 72%;
        font-size: 0.85rem;
        line-height: 1.45;
    }
    .rm-bubble-them {
        background-color: #f1f5f9;
        color: #1e293b;
        padding: 10px 15px;
        border-radius: 16px 16px 16px 4px;
        max-width: 72%;
        font-size: 0.85rem;
        line-height: 1.45;
    }
    .rm-msg-time {
        font-size: 0.66rem;
        opacity: 0.75;
        margin-top: 4px;
        text-align: right;
    }
</style>
""", unsafe_allow_html=True)

# ============================================================================
# 4. LOAD TRAINED K-MODES MODEL ASSETS
# ============================================================================
@st.cache_resource
def load_assets():
    model = joblib.load('model.joblib')
    df_students = pd.read_csv('students_model.csv')
    with open('meta.json', 'r') as f:
        meta = json.load(f)
    return model, df_students, meta

try:
    km_model, df_students, meta = load_assets()
    base_features = meta["features"]
    budget_edges = meta["budget_edges"]
except Exception as e:
    st.error(f"Error loading model assets: {e}. Please ensure model.joblib, students_model.csv, and meta.json are in the app directory.")
    st.stop()

all_interests = set()
for interests_str in df_students['interests'].dropna():
    for item in str(interests_str).split('|'):
        clean_item = item.strip()
        if clean_item:
            all_interests.add(clean_item)
all_interests = sorted(list(all_interests))

# ============================================================================
# 5. HELPER FUNCTIONS FOR DATASET PROFILE SYNC & K-MODES MATCHING
# ============================================================================
def prefill_profile_from_dataset(user_id_str):
    """If the logging-in student ID exists in students_model.csv, load their saved attributes."""
    if user_id_str in shared_store["accounts"] and "profile" in shared_store["accounts"][user_id_str]:
        st.session_state.profile_inputs = shared_store["accounts"][user_id_str]["profile"].copy()
        return

    match_rows = df_students[df_students['user_id'].astype(str) == str(user_id_str)]
    if not match_rows.empty:
        row = match_rows.iloc[0]
        clean_map = {"low": 1, "medium": 3, "high": 5}
        wake_map = {
            "early": datetime.time(5, 30),
            "mid": datetime.time(7, 30),
            "late": datetime.time(9, 30)
        }
        budget_map = {
            "low": (3000, max(5000, int(budget_edges[0]) - 500)),
            "medium": (int(budget_edges[0]), int(budget_edges[1])),
            "high": (int(budget_edges[1]) + 500, int(budget_edges[1]) + 10000)
        }
        b_min, b_max = budget_map.get(str(row.get('budget_band', 'medium')), (5000, 15000))
        raw_ints = [i.strip() for i in str(row.get('interests', '')).split('|') if i.strip() in all_interests]

        st.session_state.profile_inputs = {
            "sleep_schedule": str(row.get('sleep_schedule', 'early_bird')) if str(row.get('sleep_schedule')) in ['early_bird', 'flexible', 'night_owl'] else 'early_bird',
            "wake_time": wake_map.get(str(row.get('wake_time_band', 'mid')), datetime.time(7, 30)),
            "smoking": str(row.get('smoking', 'non_smoker')) if str(row.get('smoking')) in ['non_smoker', 'occasional', 'smoker'] else 'non_smoker',
            "drinking": str(row.get('drinking', 'non_drinker')) if str(row.get('drinking')) in ['non_drinker', 'social', 'drinker'] else 'non_drinker',
            "cleanliness": clean_map.get(str(row.get('cleanliness_band', 'high')), 4),
            "noise": clean_map.get(str(row.get('noise_band', 'low')), 2),
            "guests": str(row.get('guests_preference', 'rarely')) if str(row.get('guests_preference')) in ['rarely', 'sometimes', 'frequently'] else 'rarely',
            "study_habit": str(row.get('study_habit', 'quiet')) if str(row.get('study_habit')) in ['quiet', 'background_noise_ok', 'group_study', 'rarely_studies_at_home'] else 'quiet',
            "budget_min": b_min,
            "budget_max": b_max,
            "own_gender": str(row.get('gender', 'female')) if str(row.get('gender')) in ['female', 'male', 'non_binary', 'prefer_not_to_say'] else 'female',
            "pref_gender": str(row.get('gender_preference', 'any')) if str(row.get('gender_preference')) in ['any', 'female', 'male', 'non_binary'] else 'any',
            "food_pref": str(row.get('food_preference', 'no_preference')) if str(row.get('food_preference')) in ['no_preference', 'vegetarian', 'vegan', 'non_vegetarian'] else 'no_preference',
            "pets": str(row.get('pets', 'no_pets')) if str(row.get('pets')) in ['no_pets', 'has_pets', 'okay_with_pets', 'not_okay_with_pets'] else 'no_pets',
            "selected_interests": raw_ints,
            "location": str(row.get('location', 'Kathmandu')).title(),
            "room_type": str(row.get('room_type_preference', 'any')) if str(row.get('room_type_preference')) in ['any', 'single_room', 'shared_room', 'entire_place', 'private_room'] else 'any',
        }

def run_matching_engine(inputs):
    cleanliness_band = 'low' if inputs['cleanliness'] <= 2 else ('medium' if inputs['cleanliness'] == 3 else 'high')
    noise_band = 'low' if inputs['noise'] <= 2 else ('medium' if inputs['noise'] == 3 else 'high')

    wake_hour = inputs['wake_time'].hour
    if wake_hour < 6:
        wake_time_band = 'early'
    elif wake_hour <= 8:
        wake_time_band = 'mid'
    else:
        wake_time_band = 'late'

    input_midpoint = (inputs['budget_min'] + inputs['budget_max']) / 2.0
    if input_midpoint < budget_edges[0]:
        budget_band = 'low'
    elif input_midpoint <= budget_edges[1]:
        budget_band = 'medium'
    else:
        budget_band = 'high'

    input_profile = {
        'sleep_schedule': inputs['sleep_schedule'],
        'wake_time_band': wake_time_band,
        'smoking': inputs['smoking'],
        'drinking': inputs['drinking'],
        'cleanliness_band': cleanliness_band,
        'noise_band': noise_band,
        'guests_preference': inputs['guests'],
        'food_preference': inputs['food_pref'],
        'pets': inputs['pets'],
        'study_habit': inputs['study_habit'],
        'budget_band': budget_band
    }

    input_df = pd.DataFrame([input_profile])[base_features].astype(str)
    predicted_cluster = int(km_model.predict(input_df)[0])

    def mutual_gender_filter(candidates_df, user_g, user_p):
        cond_user_satisfied = (user_p == 'any') | (candidates_df['gender'] == user_p)
        cond_cand_satisfied = (candidates_df['gender_preference'] == 'any') | (candidates_df['gender_preference'] == user_g)
        return candidates_df[cond_user_satisfied & cond_cand_satisfied].copy()

    def compute_similarity_and_details(candidates_df, target_dict, life_feats):
        target_values = [str(target_dict[f]) for f in life_feats]
        candidate_matrix = candidates_df[life_feats].values

        sim_scores = np.mean(candidate_matrix == target_values, axis=1)
        candidates_df['similarity_score'] = sim_scores

        matching_list = []
        diff_list = []
        for _, row in candidates_df.iterrows():
            matched = [
                f.replace('_band', '').replace('_preference', '').replace('_', ' ').title()
                for f in life_feats if str(row[f]) == str(target_dict[f])
            ]
            differed = [
                f.replace('_band', '').replace('_preference', '').replace('_', ' ').title()
                for f in life_feats if str(row[f]) != str(target_dict[f])
            ]
            matching_list.append(matched)
            diff_list.append(differed)

        candidates_df['matching_items'] = matching_list
        candidates_df['different_items'] = diff_list
        return candidates_df

    def compute_interests_and_filter(candidates_df, target_interests):
        target_set = set([i.lower().strip() for i in target_interests])

        def get_shared_count(cand_int_str):
            if pd.isna(cand_int_str):
                return 0, []
            cand_set = set([i.lower().strip() for i in str(cand_int_str).split('|') if i.strip()])
            common = target_set.intersection(cand_set)
            return len(common), sorted([c.title() for c in common])

        results = [get_shared_count(row['interests']) for _, row in candidates_df.iterrows()]
        candidates_df['shared_interests_count'] = [r[0] for r in results]
        candidates_df['shared_interests_list'] = [r[1] for r in results]
        return candidates_df

    # Exclude signed-in user from candidate list
    pool_df = df_students.copy()
    my_id = str(st.session_state.current_user_id or "").strip()
    if my_id:
        pool_df = pool_df[pool_df['user_id'].astype(str) != my_id]

    cohort = pool_df[pool_df['cluster'] == predicted_cluster].copy()
    if inputs['location']:
        loc_cohort = cohort[cohort['location'].str.contains(inputs['location'], case=False, na=False)]
        if not loc_cohort.empty:
            cohort = loc_cohort.copy()

    if inputs['room_type'] and inputs['room_type'] != 'any':
        room_cohort = cohort[cohort['room_type_preference'] == inputs['room_type']]
        if not room_cohort.empty:
            cohort = room_cohort.copy()

    eligible_cohort = mutual_gender_filter(cohort, inputs['own_gender'], inputs['pref_gender'])

    if len(eligible_cohort) >= 5:
        eligible_cohort = compute_similarity_and_details(eligible_cohort, input_profile, base_features)
        eligible_cohort = compute_interests_and_filter(eligible_cohort, inputs['selected_interests'])
        final_matches = eligible_cohort.sort_values(
            by=['similarity_score', 'shared_interests_count'],
            ascending=[False, False]
        ).head(5)
    else:
        all_candidates = pool_df.copy()
        if inputs['location']:
            all_candidates = all_candidates[all_candidates['location'].str.contains(inputs['location'], case=False, na=False)]
        if inputs['room_type'] and inputs['room_type'] != 'any':
            all_candidates = all_candidates[all_candidates['room_type_preference'] == inputs['room_type']]

        eligible_all = mutual_gender_filter(all_candidates, inputs['own_gender'], inputs['pref_gender'])
        if not eligible_all.empty:
            eligible_all = compute_similarity_and_details(eligible_all, input_profile, base_features)
            eligible_all = compute_interests_and_filter(eligible_all, inputs['selected_interests'])
            final_matches = eligible_all.sort_values(
                by=['similarity_score', 'shared_interests_count'],
                ascending=[False, False]
            ).head(5)
        else:
            final_matches = pd.DataFrame()

    st.session_state.computed_matches = final_matches.reset_index(drop=True) if not final_matches.empty else pd.DataFrame()
    st.session_state.selected_interests_saved = list(inputs['selected_interests'])

def login_as_student(user_id_str, display_name=""):
    uid = str(user_id_str).strip()
    if uid not in shared_store["accounts"]:
        shared_store["accounts"][uid] = {
            "name": display_name.strip() or f"Student #{uid}",
            "password": ""
        }
    elif display_name.strip():
        shared_store["accounts"][uid]["name"] = display_name.strip()

    st.session_state.current_user_id = uid
    prefill_profile_from_dataset(uid)
    run_matching_engine(st.session_state.profile_inputs)
    st.session_state.view = "dashboard"
    st.session_state.active_nav = "Overview"

# ============================================================================
# 6. PUBLIC LANDING HOME PAGE & AUTH VIEWS (WHEN NOT LOGGED IN)
# ============================================================================
if st.session_state.current_user_id is None:
    # Top Navbar matching React Home Page
    nav_c1, nav_c2, nav_c3, nav_c4 = st.columns([3.8, 1.2, 1.1, 1.3])
    with nav_c1:
        st.markdown(f"""
        <div style="display:flex; align-items:center; gap:28px; padding-top:4px;">
            <div style="display:flex; align-items:center; gap:10px;">
                <div style="width:34px; height:34px; background:#7c3aed; border-radius:10px; display:flex; align-items:center; justify-content:center;">
                    {ICONS['logo']}
                </div>
                <span style="font-size:1.25rem; font-weight:800; color:#0f172a; letter-spacing:-0.02em;">RoomMatch</span>
            </div>
            <div style="display:flex; align-items:center; gap:20px; font-size:0.86rem; font-weight:500; color:#475569;">
                <a href="#how-it-works" style="text-decoration:none; color:#475569;">How it works</a>
                <a href="#features" style="text-decoration:none; color:#475569;">Features</a>
                <a href="#privacy" style="text-decoration:none; color:#475569;">Privacy</a>
            </div>
        </div>
        """, unsafe_allow_html=True)
    with nav_c2:
        if st.session_state.view != "home":
            if st.button("Home", key="top_home_btn", type="secondary", use_container_width=True):
                st.session_state.view = "home"
                st.rerun()
    with nav_c3:
        if st.button("Sign in", key="top_signin_btn", type="secondary", use_container_width=True):
            st.session_state.view = "login"
            st.rerun()
    with nav_c4:
        if st.button("Get started", key="top_getstarted_btn", type="primary", use_container_width=True):
            st.session_state.view = "register"
            st.rerun()

    st.markdown("<hr style='border:none; border-top:1px solid #f1f5f9; margin: 12px 0 28px 0;'>", unsafe_allow_html=True)

    # ---------------- HOME PAGE VIEW ----------------
    if st.session_state.view == "home":
        hero_left, hero_right = st.columns([1.05, 1.0], gap="large")
        with hero_left:
            st.markdown("""
            <div style="padding-top: 18px;">
                <h1 style="font-size: 3.1rem; font-weight: 900; color: #0f172a; line-height: 1.08; letter-spacing: -0.03em; margin-bottom: 20px;">
                    Find a roommate whose routine fits yours.
                </h1>
                <p style="font-size: 1.05rem; color: #475569; line-height: 1.65; margin-bottom: 28px;">
                    RoomMatch compares sleep schedules, cleanliness habits, study routines, and accommodation preferences to find your ideal university roommate.
                </p>
            </div>
            """, unsafe_allow_html=True)

            cta1, cta2 = st.columns([1.2, 1.0])
            with cta1:
                if st.button("Create student account", key="hero_create_btn", type="primary", use_container_width=True):
                    st.session_state.view = "register"
                    st.rerun()
            with cta2:
                if st.button("Sign in with Student ID", key="hero_signin_btn", type="secondary", use_container_width=True):
                    st.session_state.view = "login"
                    st.rerun()

        with hero_right:
            st.markdown("""
            <div style="background:#ffffff; padding:12px; border-radius:26px; border:1px solid #f1f5f9; box-shadow: 0 20px 40px -15px rgba(15, 23, 42, 0.12);">
                <img src="https://images.unsplash.com/photo-1522202176988-66273c2fd55f?auto=format&fit=crop&w=900&q=80"
                     alt="Students studying together"
                     style="width:100%; height:340px; object-fit:cover; border-radius:18px; display:block;" />
            </div>
            """, unsafe_allow_html=True)

        # Smart Compatibility Matching Section
        st.markdown("""
        <div id="features" style="margin-top: 64px; padding: 48px 24px; background-color: #f8fafc; border-radius: 28px;">
            <div style="text-align: center; margin-bottom: 36px;">
                <h2 style="font-size: 1.95rem; font-weight: 800; color: #0f172a; margin-bottom: 8px;">Smart Compatibility Matching</h2>
                <p style="font-size: 0.95rem; color: #64748b; margin: 0;">Designed around actual daily lifestyle habits rather than random guessing.</p>
            </div>
        """, unsafe_allow_html=True)

        f1, f2, f3 = st.columns(3, gap="medium")
        with f1:
            st.markdown(f"""
            <div style="background:#ffffff; padding:28px; border-radius:20px; border:1px solid #f1f5f9; box-shadow:0 2px 8px rgba(15,23,42,0.03); height:100%;">
                <div style="width:44px; height:44px; border-radius:12px; background:#f5f3ff; display:flex; align-items:center; justify-content:center; margin-bottom:16px;">
                    {ICONS['clock_purple']}
                </div>
                <h3 style="font-size:1.1rem; font-weight:800; color:#0f172a; margin-bottom:8px;">Sleep Schedules</h3>
                <p style="font-size:0.86rem; color:#64748b; line-height:1.55; margin:0;">Match with early risers or night owls so your sleep routines never clash.</p>
            </div>
            """, unsafe_allow_html=True)
        with f2:
            st.markdown(f"""
            <div style="background:#ffffff; padding:28px; border-radius:20px; border:1px solid #f1f5f9; box-shadow:0 2px 8px rgba(15,23,42,0.03); height:100%;">
                <div style="width:44px; height:44px; border-radius:12px; background:#dcfce7; display:flex; align-items:center; justify-content:center; margin-bottom:16px;">
                    {ICONS['check_green']}
                </div>
                <h3 style="font-size:1.1rem; font-weight:800; color:#0f172a; margin-bottom:8px;">Cleanliness & Habits</h3>
                <p style="font-size:0.86rem; color:#64748b; line-height:1.55; margin:0;">Align on room tidiness, guest rules, and study volume preferences.</p>
            </div>
            """, unsafe_allow_html=True)
        with f3:
            st.markdown(f"""
            <div style="background:#ffffff; padding:28px; border-radius:20px; border:1px solid #f1f5f9; box-shadow:0 2px 8px rgba(15,23,42,0.03); height:100%;">
                <div style="width:44px; height:44px; border-radius:12px; background:#f3e8ff; display:flex; align-items:center; justify-content:center; margin-bottom:16px;">
                    {ICONS['home_purple']}
                </div>
                <h3 style="font-size:1.1rem; font-weight:800; color:#0f172a; margin-bottom:8px;">Accommodation Needs</h3>
                <p style="font-size:0.86rem; color:#64748b; line-height:1.55; margin:0;">Filter by budget range, location preferences, and single or shared room options.</p>
            </div>
            """, unsafe_allow_html=True)

        st.markdown("</div>", unsafe_allow_html=True)

        # How RoomMatch Works Section
        st.markdown("""
        <div id="how-it-works" style="margin-top: 56px; padding: 20px 10px;">
            <h2 style="text-align:center; font-size:1.95rem; font-weight:800; color:#0f172a; margin-bottom:36px;">How RoomMatch Works</h2>
        </div>
        """, unsafe_allow_html=True)

        s1, s2, s3 = st.columns(3, gap="medium")
        with s1:
            st.markdown("""
            <div style="background:#ffffff; padding:28px; border-radius:20px; border:1px solid #f1f5f9; box-shadow:0 2px 8px rgba(15,23,42,0.03); text-align:center;">
                <div style="width:44px; height:44px; border-radius:9999px; background:#0f172a; color:#ffffff; font-weight:800; display:flex; align-items:center; justify-content:center; margin:0 auto 16px auto;">1</div>
                <h3 style="font-size:1.05rem; font-weight:800; color:#0f172a; margin-bottom:8px;">Create Your Account</h3>
                <p style="font-size:0.85rem; color:#64748b; line-height:1.55; margin:0;">Register or sign in with your Student ID to join your university network.</p>
            </div>
            """, unsafe_allow_html=True)
        with s2:
            st.markdown("""
            <div style="background:#ffffff; padding:28px; border-radius:20px; border:1px solid #f1f5f9; box-shadow:0 2px 8px rgba(15,23,42,0.03); text-align:center;">
                <div style="width:44px; height:44px; border-radius:9999px; background:#7c3aed; color:#ffffff; font-weight:800; display:flex; align-items:center; justify-content:center; margin:0 auto 16px auto;">2</div>
                <h3 style="font-size:1.05rem; font-weight:800; color:#0f172a; margin-bottom:8px;">Complete Lifestyle Questionnaire</h3>
                <p style="font-size:0.85rem; color:#64748b; line-height:1.55; margin:0;">Answer key questions about your sleep, study habits, tidiness, and budget.</p>
            </div>
            """, unsafe_allow_html=True)
        with s3:
            st.markdown("""
            <div style="background:#ffffff; padding:28px; border-radius:20px; border:1px solid #f1f5f9; box-shadow:0 2px 8px rgba(15,23,42,0.03); text-align:center;">
                <div style="width:44px; height:44px; border-radius:9999px; background:#0f172a; color:#ffffff; font-weight:800; display:flex; align-items:center; justify-content:center; margin:0 auto 16px auto;">3</div>
                <h3 style="font-size:1.05rem; font-weight:800; color:#0f172a; margin-bottom:8px;">Connect & Chat Safely</h3>
                <p style="font-size:0.85rem; color:#64748b; line-height:1.55; margin:0;">Send conversation requests to compatible matches and chat once they accept.</p>
            </div>
            """, unsafe_allow_html=True)

        # Privacy Section
        st.markdown(f"""
        <div id="privacy" style="margin-top: 56px; padding: 48px 24px; background-color: #f8fafc; border-radius: 28px; text-align: center;">
            <div style="width:48px; height:48px; border-radius:16px; background:#f3e8ff; display:flex; align-items:center; justify-content:center; margin:0 auto 16px auto;">
                {ICONS['user_purple']}
            </div>
            <h2 style="font-size:1.85rem; font-weight:800; color:#0f172a; margin-bottom:10px;">Privacy & Verification First</h2>
            <p style="font-size:0.92rem; color:#64748b; max-width:620px; margin:0 auto; line-height:1.6;">
                RoomMatch uses consent-based messaging. Conversations only open when the receiving student accepts your request.
            </p>
        </div>
        <div style="text-align:center; padding: 28px 0 8px 0; font-size:0.8rem; color:#94a3b8;">
            © {datetime.datetime.now().year} RoomMatch.
        </div>
        """, unsafe_allow_html=True)

    # ---------------- SIGN IN VIEW ----------------
    elif st.session_state.view == "login":
        _, login_col, _ = st.columns([1, 1.4, 1])
        with login_col:
            with st.container(border=True):
                st.markdown("""
                <h2 style="font-size:1.6rem; font-weight:800; color:#0f172a; margin-bottom:4px;">Welcome back</h2>
                <p style="font-size:0.84rem; color:#64748b; margin-bottom:18px;">
                    Sign in using any Student / User ID (including a matched student's ID to accept incoming requests).
                </p>
                """, unsafe_allow_html=True)

                sample_ids = df_students['user_id'].astype(str).head(6).tolist()
                st.caption(f"Sample Student IDs in dataset: {', '.join(sample_ids)}")

                with st.form("signin_form"):
                    login_uid = st.text_input("Student / User ID", placeholder="e.g. 1 or 1042")
                    login_pwd = st.text_input("Password", type="password", placeholder="Enter password (or leave blank for dataset IDs)")
                    submitted_login = st.form_submit_button("Sign in", type="primary", use_container_width=True)

                    if submitted_login:
                        clean_uid = login_uid.strip()
                        if not clean_uid:
                            st.error("Please enter a Student / User ID.")
                        else:
                            acc = shared_store["accounts"].get(clean_uid)
                            if acc and acc.get("password") and login_pwd != acc["password"]:
                                st.error("Incorrect password for this Student ID.")
                            else:
                                login_as_student(clean_uid)
                                st.rerun()

                if st.button("New to RoomMatch? Create an account", key="switch_to_reg", type="secondary", use_container_width=True):
                    st.session_state.view = "register"
                    st.rerun()

    # ---------------- CREATE STUDENT ACCOUNT VIEW ----------------
    elif st.session_state.view == "register":
        _, reg_col, _ = st.columns([1, 1.5, 1])
        with reg_col:
            with st.container(border=True):
                st.markdown("""
                <h2 style="font-size:1.6rem; font-weight:800; color:#0f172a; margin-bottom:4px;">Create your student account</h2>
                <p style="font-size:0.84rem; color:#64748b; margin-bottom:18px;">
                    Choose a Student ID and name so potential roommates can identify you when you connect.
                </p>
                """, unsafe_allow_html=True)

                with st.form("register_form"):
                    reg_uid = st.text_input("Student / User ID", placeholder="e.g. 5001")
                    reg_name = st.text_input("Full name (optional)", placeholder="e.g. Daniella Bwiza")
                    reg_pwd = st.text_input("Password", type="password", placeholder="Create a password")
                    reg_confirm = st.text_input("Confirm password", type="password", placeholder="Repeat password")
                    submitted_reg = st.form_submit_button("Create account", type="primary", use_container_width=True)

                    if submitted_reg:
                        clean_uid = reg_uid.strip()
                        if not clean_uid:
                            st.error("Please enter a Student / User ID.")
                        elif reg_pwd != reg_confirm:
                            st.error("Passwords do not match.")
                        else:
                            shared_store["accounts"][clean_uid] = {
                                "name": reg_name.strip() or f"Student #{clean_uid}",
                                "password": reg_pwd
                            }
                            login_as_student(clean_uid, reg_name)
                            st.session_state.active_nav = "My profile"
                            st.rerun()

                if st.button("Already registered? Log in", key="switch_to_login", type="secondary", use_container_width=True):
                    st.session_state.view = "login"
                    st.rerun()

    st.stop()

# ============================================================================
# 7. AUTHENTICATED STUDENT WORKSPACE (SIDEBAR + 4 VIEWS)
# ============================================================================
my_uid = str(st.session_state.current_user_id)
my_account = shared_store["accounts"].get(my_uid, {"name": f"Student #{my_uid}"})
my_display_name = my_account.get("name") or f"Student #{my_uid}"

# Compute incoming pending requests & active conversations for logged-in student
my_incoming_pending = [
    r for r in shared_store["requests"]
    if str(r["receiver_id"]) == my_uid and r["status"] == "pending"
]
my_all_requests = [
    r for r in shared_store["requests"]
    if (str(r["sender_id"]) == my_uid or str(r["receiver_id"]) == my_uid) and r["status"] in ["pending", "accepted"]
]

# Dark Slate Left Sidebar
with st.sidebar:
    st.markdown(f"""
    <div style="display:flex; align-items:center; gap:12px; padding: 6px 4px 22px 4px;">
        <div style="width:36px; height:36px; background:#7c3aed; border-radius:10px; display:flex; align-items:center; justify-content:center;">
            {ICONS['logo']}
        </div>
        <span style="font-size:1.25rem; font-weight:800; color:#ffffff; letter-spacing:-0.02em;">RoomMatch</span>
    </div>
    <p style="font-size:0.68rem; font-weight:700; color:#64748b; letter-spacing:0.08em; text-transform:uppercase; margin: 0 0 8px 8px;">YOUR SPACE</p>
    """, unsafe_allow_html=True)

    badge_str = f" ({len(my_incoming_pending)})" if len(my_incoming_pending) > 0 else ""
    nav_items = [
        ("Overview", "Overview"),
        ("Matches", "Matches"),
        ("Messages", f"Messages{badge_str}"),
        ("My profile", "My profile"),
    ]

    for key, label in nav_items:
        btn_type = "primary" if st.session_state.active_nav == key else "secondary"
        if st.button(label, key=f"nav_{key}", type=btn_type, use_container_width=True):
            st.session_state.active_nav = key
            st.rerun()

    st.markdown("<div style='height: 36px;'></div>", unsafe_allow_html=True)

    avatar_initials = my_uid[-2:].upper() if len(my_uid) >= 2 else "ST"
    st.markdown(f"""
    <div style="background: rgba(30, 41, 59, 0.8); border: 1px solid #334155; border-radius: 16px; padding: 12px 14px; display:flex; align-items:center; gap:10px; margin-bottom: 12px;">
        <div style="width:36px; height:36px; border-radius:9999px; background:#7c3aed; color:#ffffff; font-weight:800; font-size:0.78rem; display:flex; align-items:center; justify-content:center; flex-shrink:0;">
            {html.escape(avatar_initials)}
        </div>
        <div style="overflow:hidden;">
            <div style="font-size:0.82rem; font-weight:700; color:#ffffff; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">
                {html.escape(my_display_name)}
            </div>
            <div style="font-size:0.68rem; color:#94a3b8;">Student ID #{html.escape(my_uid)}</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    if st.button("Sign out / Switch ID", key="sidebar_logout_btn", type="secondary", use_container_width=True):
        st.session_state.current_user_id = None
        st.session_state.computed_matches = None
        st.session_state.active_request_id = None
        st.session_state.view = "home"
        st.rerun()

# Top Header Bar inside Dashboard
matches_count = len(st.session_state.computed_matches) if st.session_state.computed_matches is not None else 0
st.markdown(f"""
<div class="rm-topbar">
    <div>
        <div style="font-size:0.92rem; font-weight:800; color:#1e293b;">RoomMatch Student Workspace</div>
        <div style="font-size:0.75rem; color:#64748b;">Signed in as {html.escape(my_display_name)} (ID #{html.escape(my_uid)})</div>
    </div>
    <div style="display:flex; align-items:center; gap:10px;">
        <span class="rm-notif-pill">{len(my_incoming_pending)} Incoming Request{'' if len(my_incoming_pending) == 1 else 's'}</span>
        <span class="rm-user-pill">ID #{html.escape(my_uid)}</span>
    </div>
</div>
""", unsafe_allow_html=True)

# Incoming Request Alert Banner if another student sent a request to this User ID
if my_incoming_pending and st.session_state.active_nav != "Messages":
    latest_req = my_incoming_pending[0]
    with st.container(border=True):
        al1, al2 = st.columns([3.2, 1.2])
        with al1:
            st.markdown(
                f"**New Conversation Request:** **{html.escape(latest_req['sender_name'])}** (ID #{html.escape(str(latest_req['sender_id']))}) wants to connect with you ({latest_req['score']}% match)."
            )
        with al2:
            if st.button("Review in Messages", key="banner_review_btn", type="primary", use_container_width=True):
                st.session_state.active_request_id = latest_req["id"]
                st.session_state.active_nav = "Messages"
                st.rerun()

# ============================================================================
# VIEW A: OVERVIEW TAB
# ============================================================================
if st.session_state.active_nav == "Overview":
    hour = datetime.datetime.now().hour
    greeting = "Good morning" if hour < 12 else ("Good afternoon" if hour < 18 else "Good evening")

    very_high_count = 0
    if st.session_state.computed_matches is not None and not st.session_state.computed_matches.empty:
        very_high_count = int((st.session_state.computed_matches['similarity_score'] >= 0.80).sum())

    st.markdown(f"""
    <div style="margin-bottom: 22px;">
        <span style="font-size: 0.72rem; font-weight: 800; color: #7c3aed; letter-spacing: 0.08em; text-transform: uppercase;">STUDENT DASHBOARD</span>
        <h1 style="font-size: 1.9rem; font-weight: 800; color: #0f172a; margin: 4px 0 6px 0;">{greeting}, {html.escape(my_display_name)}</h1>
        <p style="font-size: 0.86rem; color: #64748b; margin: 0;">Your housing search is taking shape. Review your top roommate matches or respond to conversation requests.</p>
    </div>
    """, unsafe_allow_html=True)

    k1, k2, k3, k4 = st.columns(4, gap="medium")
    with k1:
        st.markdown("""
        <div class="rm-kpi-card">
            <div class="rm-kpi-label">Profile completion</div>
            <div class="rm-kpi-val">100%</div>
            <div class="rm-kpi-sub">Lifestyle routine synced</div>
        </div>
        """, unsafe_allow_html=True)
    with k2:
        st.markdown(f"""
        <div class="rm-kpi-card">
            <div class="rm-kpi-label">Potential matches</div>
            <div class="rm-kpi-val">{matches_count}</div>
            <div class="rm-kpi-sub">Based on current filters</div>
        </div>
        """, unsafe_allow_html=True)
    with k3:
        st.markdown(f"""
        <div class="rm-kpi-card">
            <div class="rm-kpi-label">High compatibility</div>
            <div class="rm-kpi-val">{very_high_count}</div>
            <div class="rm-kpi-sub">80%+ routine alignment</div>
        </div>
        """, unsafe_allow_html=True)
    with k4:
        st.markdown(f"""
        <div class="rm-kpi-card">
            <div class="rm-kpi-label">Active threads</div>
            <div class="rm-kpi-val">{len(my_all_requests)}</div>
            <div class="rm-kpi-sub">{len(my_incoming_pending)} awaiting your response</div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("""
    <div class="rm-strength-card">
        <span style="font-size:0.68rem; font-weight:800; letter-spacing:0.1em; color:#94a3b8; text-transform:uppercase;">PROFILE STRENGTH</span>
        <div style="display:flex; align-items:baseline; gap:6px; margin-top:6px;">
            <span style="font-size:2.1rem; font-weight:800; color:#ffffff;">100</span>
            <span style="font-size:0.85rem; color:#94a3b8;">/100</span>
        </div>
        <div class="rm-progress-track">
            <div class="rm-progress-fill" style="width: 100%;"></div>
        </div>
        <p style="font-size:0.8rem; color:#cbd5e1; margin:0;">
            Your lifestyle preferences are active. To test receiving a request, sign out in the sidebar and sign in using the matched Student ID!
        </p>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("<div style='height: 16px;'></div>", unsafe_allow_html=True)
    b1, b2, _ = st.columns([1.4, 1.4, 3])
    with b1:
        if st.button("Explore Matches", key="ov_matches_btn", type="primary", use_container_width=True):
            st.session_state.active_nav = "Matches"
            st.rerun()
    with b2:
        if st.button("Edit My Profile", key="ov_profile_btn", type="secondary", use_container_width=True):
            st.session_state.active_nav = "My profile"
            st.rerun()

# ============================================================================
# VIEW B: MY PROFILE TAB
# ============================================================================
elif st.session_state.active_nav == "My profile":
    st.markdown("""
    <div style="margin-bottom: 20px;">
        <span style="font-size: 0.72rem; font-weight: 800; color: #7c3aed; letter-spacing: 0.08em; text-transform: uppercase;">PROFILE & PREFERENCES</span>
        <h1 style="font-size: 1.85rem; font-weight: 800; color: #0f172a; margin: 4px 0 4px 0;">Make your matches more accurate</h1>
        <p style="font-size: 0.84rem; color: #64748b; margin: 0;">Update your lifestyle preferences below and save to recalculate your roommate matches.</p>
    </div>
    """, unsafe_allow_html=True)

    saved = st.session_state.profile_inputs
    col1, col2 = st.columns(2, gap="large")

    with col1:
        with st.container(border=True):
            st.markdown(f"""
            <div class="rm-section-header">
                <div class="rm-section-icon">{ICONS['sun']}</div>
                <h3 class="rm-section-title">Lifestyle & Daily Routine</h3>
            </div>
            """, unsafe_allow_html=True)

            sleep_opts = ['early_bird', 'flexible', 'night_owl']
            sleep_schedule = st.selectbox(
                "Sleep Schedule",
                sleep_opts,
                index=sleep_opts.index(saved['sleep_schedule']),
                format_func=lambda x: x.replace('_', ' ').title()
            )
            wake_time = st.time_input("Normal Wake-up Time", saved['wake_time'])

            smoke_opts = ['non_smoker', 'occasional', 'smoker']
            smoking = st.selectbox(
                "Smoking Preference",
                smoke_opts,
                index=smoke_opts.index(saved['smoking']),
                format_func=lambda x: x.replace('_', ' ').title()
            )

            drink_opts = ['non_drinker', 'social', 'drinker']
            drinking = st.selectbox(
                "Drinking Preference",
                drink_opts,
                index=drink_opts.index(saved['drinking']),
                format_func=lambda x: x.replace('_', ' ').title()
            )

            cleanliness = st.slider("Cleanliness Level (1: Low, 5: High)", 1, 5, saved['cleanliness'])
            noise = st.slider("Noise Tolerance (1: Low, 5: High)", 1, 5, saved['noise'])

            guest_opts = ['rarely', 'sometimes', 'frequently']
            guests = st.selectbox(
                "Guest Frequency Preference",
                guest_opts,
                index=guest_opts.index(saved['guests']),
                format_func=lambda x: x.replace('_', ' ').title()
            )

            study_opts = ['quiet', 'background_noise_ok', 'group_study', 'rarely_studies_at_home']
            study_habit = st.selectbox(
                "Study Habit Environment",
                study_opts,
                index=study_opts.index(saved['study_habit']),
                format_func=lambda x: x.replace('_', ' ').title()
            )

    with col2:
        with st.container(border=True):
            st.markdown(f"""
            <div class="rm-section-header">
                <div class="rm-section-icon">{ICONS['wallet']}</div>
                <h3 class="rm-section-title">Budget & Eligibility Preferences</h3>
            </div>
            """, unsafe_allow_html=True)

            b_col1, b_col2 = st.columns(2)
            with b_col1:
                budget_min = st.number_input("Minimum Monthly Budget (NPR)", value=saved['budget_min'], step=500)
            with b_col2:
                budget_max = st.number_input("Maximum Monthly Budget (NPR)", value=saved['budget_max'], step=500)

            g_col1, g_col2 = st.columns(2)
            with g_col1:
                own_g_opts = ['female', 'male', 'non_binary', 'prefer_not_to_say']
                own_gender = st.selectbox(
                    "Your Gender",
                    own_g_opts,
                    index=own_g_opts.index(saved['own_gender']),
                    format_func=lambda x: x.replace('_', ' ').title()
                )
            with g_col2:
                pref_g_opts = ['any', 'female', 'male', 'non_binary']
                pref_gender = st.selectbox(
                    "Preferred Roommate Gender",
                    pref_g_opts,
                    index=pref_g_opts.index(saved['pref_gender']),
                    format_func=lambda x: x.replace('_', ' ').title()
                )

            food_opts = ['no_preference', 'vegetarian', 'vegan', 'non_vegetarian']
            food_pref = st.selectbox(
                "Food Preference",
                food_opts,
                index=food_opts.index(saved['food_pref']),
                format_func=lambda x: x.replace('_', ' ').title()
            )

            pet_opts = ['no_pets', 'has_pets', 'okay_with_pets', 'not_okay_with_pets']
            pets = st.selectbox(
                "Pets Preference",
                pet_opts,
                index=pet_opts.index(saved['pets']),
                format_func=lambda x: x.replace('_', ' ').title()
            )

            with st.expander("Optional Housing & Interest Filters", expanded=True):
                selected_interests = st.multiselect("Select Your Interests", all_interests, default=saved['selected_interests'])
                location = st.text_input("Preferred Location (e.g. Kathmandu, Lalitpur, Bhaktapur)", saved['location'])
                room_opts = ['any', 'single_room', 'shared_room', 'entire_place', 'private_room']
                room_type = st.selectbox(
                    "Room Type Preference",
                    room_opts,
                    index=room_opts.index(saved['room_type']),
                    format_func=lambda x: x.replace('_', ' ').title()
                )

    st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)

    if st.button("Save Preferences & Find Matches", type="primary", use_container_width=True):
        if budget_min > budget_max:
            st.error("Minimum budget cannot be greater than maximum budget.")
        else:
            updated_inputs = {
                "sleep_schedule": sleep_schedule,
                "wake_time": wake_time,
                "smoking": smoking,
                "drinking": drinking,
                "cleanliness": cleanliness,
                "noise": noise,
                "guests": guests,
                "study_habit": study_habit,
                "budget_min": budget_min,
                "budget_max": budget_max,
                "own_gender": own_gender,
                "pref_gender": pref_gender,
                "food_pref": food_pref,
                "pets": pets,
                "selected_interests": selected_interests,
                "location": location,
                "room_type": room_type,
            }
            st.session_state.profile_inputs = updated_inputs
            shared_store["accounts"].setdefault(my_uid, {"name": my_display_name, "password": ""})["profile"] = updated_inputs.copy()
            run_matching_engine(updated_inputs)
            st.session_state.active_nav = "Matches"
            st.rerun()

# ============================================================================
# VIEW C: MATCHES TAB
# ============================================================================
elif st.session_state.active_nav == "Matches":
    if st.session_state.computed_matches is None:
        run_matching_engine(st.session_state.profile_inputs)

    final_matches_df = st.session_state.computed_matches
    saved_interests = st.session_state.selected_interests_saved

    st.markdown("""
    <div style="margin-bottom: 18px;">
        <span style="font-size: 0.72rem; font-weight: 800; color: #7c3aed; letter-spacing: 0.08em; text-transform: uppercase;">RECOMMENDATIONS</span>
        <h1 style="font-size: 1.85rem; font-weight: 800; color: #0f172a; margin: 4px 0 4px 0;">People who fit your rhythm</h1>
        <p style="font-size: 0.84rem; color: #64748b; margin: 0;">Sorted by how closely their daily routines and living preferences match yours. Request to connect with one or more matches below.</p>
    </div>
    """, unsafe_allow_html=True)

    if final_matches_df is None or final_matches_df.empty:
        st.warning("No compatible matches found matching your current filters. Try widening your location or room type preferences in My profile.")
    else:
        for idx, row in final_matches_df.iterrows():
            match_percentage = int(round(row['similarity_score'] * 100))
            if match_percentage >= 85:
                tier_label = "Very high"
            elif match_percentage >= 70:
                tier_label = "High"
            elif match_percentage >= 50:
                tier_label = "Moderate"
            else:
                tier_label = "Low"

            student_id_str = str(row['user_id'])
            target_acc = shared_store["accounts"].get(student_id_str)
            target_name = target_acc["name"] if target_acc else f"Student #{student_id_str}"
            initials = student_id_str[-2:].upper() if len(student_id_str) >= 2 else "ST"
            gender_label = str(row['gender']).replace('_', ' ').title()
            room_label = str(row['room_type_preference']).replace('_', ' ').title()
            loc_label = str(row['location']).title()

            shared_pills_html = "".join([
                f'<span class="rm-tag-shared">{ICONS["check"]} {html.escape(item)}</span>'
                for item in row['matching_items']
            ])
            diff_pills_html = "".join([
                f'<span class="rm-tag-diff">{html.escape(item)}</span>'
                for item in row['different_items']
            ])

            if saved_interests:
                if row['shared_interests_list']:
                    interests_html = "".join([
                        f'<span class="rm-tag-interest">{html.escape(interest)}</span>'
                        for interest in row['shared_interests_list']
                    ])
                else:
                    interests_html = '<span class="rm-tag-diff">No overlapping selected interests</span>'
            else:
                raw_ints = [i.strip().title() for i in str(row['interests']).split('|') if i.strip()]
                interests_html = "".join([
                    f'<span class="rm-tag-interest">{html.escape(interest)}</span>'
                    for interest in raw_ints[:5]
                ])

            aligned_block = shared_pills_html if shared_pills_html else '<span class="rm-tag-diff">No exact trait matches</span>'
            diff_section_html = (
                f'<div style="margin-top: 12px;">'
                f'<div style="font-size: 0.68rem; font-weight: 700; color: #94a3b8; text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 6px;">Differing Traits</div>'
                f'<div class="rm-tags-row">{diff_pills_html}</div>'
                f'</div>'
                if diff_pills_html else ''
            )
            interests_heading = "Shared Interests" if saved_interests else "Profile Interests"

            card_html = (
                f'<div class="rm-match-card">'
                f'<div class="rm-card-top">'
                f'<div class="rm-student-info">'
                f'<div class="rm-avatar">{html.escape(initials)}</div>'
                f'<div>'
                f'<div class="rm-student-name">'
                f'{html.escape(target_name)} '
                f'<span class="rm-meta-pill">ID #{html.escape(student_id_str)}</span> '
                f'<span class="rm-meta-pill">{html.escape(gender_label)}</span> '
                f'<span class="rm-meta-pill">{html.escape(room_label)}</span>'
                f'</div>'
                f'<div class="rm-student-sub">{ICONS["pin"]} <span>{html.escape(loc_label)}</span></div>'
                f'</div>'
                f'</div>'
                f'<div class="rm-score-box">'
                f'<div class="rm-score-val">{match_percentage}%</div>'
                f'<div class="rm-score-tag">{tier_label}</div>'
                f'</div>'
                f'</div>'
                f'<div style="margin-top: 10px;">'
                f'<div style="font-size: 0.68rem; font-weight: 700; color: #64748b; text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 6px;">Aligned Lifestyle Traits</div>'
                f'<div class="rm-tags-row">{aligned_block}</div>'
                f'</div>'
                f'{diff_section_html}'
                f'<div style="margin-top: 12px; padding-top: 12px; border-top: 1px solid #f1f5f9;">'
                f'<div style="font-size: 0.68rem; font-weight: 700; color: #64748b; text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 6px;">{interests_heading}</div>'
                f'<div class="rm-tags-row">{interests_html}</div>'
                f'</div>'
                f'</div>'
            )
            st.markdown(card_html, unsafe_allow_html=True)

            # Find existing request between my_uid and student_id_str in shared_store
            existing_req = next(
                (
                    r for r in shared_store["requests"]
                    if (str(r["sender_id"]) == my_uid and str(r["receiver_id"]) == student_id_str)
                    or (str(r["sender_id"]) == student_id_str and str(r["receiver_id"]) == my_uid)
                ),
                None
            )

            act_c1, act_c2, _ = st.columns([2.0, 2.0, 3.0])
            if existing_req is None:
                with act_c1:
                    if st.button("Request conversation", key=f"req_{student_id_str}_{idx}", type="primary", use_container_width=True):
                        new_req_id = f"{my_uid}__{student_id_str}"
                        shared_store["requests"].append({
                            "id": new_req_id,
                            "sender_id": my_uid,
                            "sender_name": my_display_name,
                            "receiver_id": student_id_str,
                            "receiver_name": target_name,
                            "score": match_percentage,
                            "location": loc_label,
                            "room": room_label,
                            "status": "pending",
                            "created_at": datetime.datetime.now().strftime("%I:%M %p")
                        })
                        st.rerun()
            elif existing_req["status"] == "pending":
                if str(existing_req["sender_id"]) == my_uid:
                    with act_c1:
                        st.markdown(
                            f'<div style="padding: 9px 14px; background:#fefce8; border:1px solid #fef08a; border-radius:12px; color:#854d0e; font-size:0.76rem; font-weight:700; text-align:center;">Request Sent — Awaiting ID #{html.escape(student_id_str)}</div>',
                            unsafe_allow_html=True
                        )
                else:
                    with act_c1:
                        if st.button("Accept Request", key=f"acc_card_{existing_req['id']}", type="primary", use_container_width=True):
                            existing_req["status"] = "accepted"
                            st.session_state.active_request_id = existing_req["id"]
                            st.session_state.active_nav = "Messages"
                            st.rerun()
                    with act_c2:
                        if st.button("Decline", key=f"dec_card_{existing_req['id']}", type="secondary", use_container_width=True):
                            existing_req["status"] = "declined"
                            st.rerun()
            elif existing_req["status"] == "accepted":
                with act_c1:
                    if st.button("Open conversation", key=f"open_chat_{existing_req['id']}", type="primary", use_container_width=True):
                        st.session_state.active_request_id = existing_req["id"]
                        st.session_state.active_nav = "Messages"
                        st.rerun()
                with act_c2:
                    st.markdown(
                        '<div style="padding: 9px 14px; background:#f0fdf4; border:1px solid #bbf7d0; border-radius:12px; color:#166534; font-size:0.78rem; font-weight:700; text-align:center;">Connected</div>',
                        unsafe_allow_html=True
                    )
            elif existing_req["status"] == "declined":
                with act_c1:
                    st.markdown(
                        '<div style="padding: 9px 14px; background:#f8fafc; border:1px solid #e2e8f0; border-radius:12px; color:#94a3b8; font-size:0.76rem; font-weight:700; text-align:center;">Request Declined</div>',
                        unsafe_allow_html=True
                    )

            st.markdown("<div style='height: 6px;'></div>", unsafe_allow_html=True)

# ============================================================================
# VIEW D: MESSAGES TAB (CONSENT-BASED TWO-SIDED MESSAGING)
# ============================================================================
elif st.session_state.active_nav == "Messages":
    st.markdown("""
    <div style="margin-bottom: 18px;">
        <span style="font-size: 0.72rem; font-weight: 800; color: #7c3aed; letter-spacing: 0.08em; text-transform: uppercase;">MESSAGES</span>
        <h1 style="font-size: 1.85rem; font-weight: 800; color: #0f172a; margin: 4px 0 4px 0;">Your conversations</h1>
        <p style="font-size: 0.84rem; color: #64748b; margin: 0;">When a student logs in with their User ID, they can accept or decline incoming requests and reply directly.</p>
    </div>
    """, unsafe_allow_html=True)

    if not my_all_requests:
        with st.container(border=True):
            st.markdown("""
            <div style="padding: 48px 20px; text-align: center;">
                <div style="font-size: 0.95rem; font-weight: 700; color: #1e293b; margin-bottom: 6px;">No conversations yet</div>
                <div style="font-size: 0.82rem; color: #64748b;">Go to <strong>Matches</strong> and click <strong>Request conversation</strong> to connect with a roommate.</div>
            </div>
            """, unsafe_allow_html=True)
    else:
        list_col, chat_col = st.columns([1.25, 2.3], gap="large")

        with list_col:
            with st.container(border=True):
                st.markdown(f"""
                <div class="rm-section-header">
                    <div class="rm-section-icon">{ICONS['message']}</div>
                    <h3 class="rm-section-title">Requests & Chats ({len(my_all_requests)})</h3>
                </div>
                """, unsafe_allow_html=True)

                for req in my_all_requests:
                    is_incoming = str(req["receiver_id"]) == my_uid
                    partner_id = str(req["sender_id"]) if is_incoming else str(req["receiver_id"])
                    partner_name = req["sender_name"] if is_incoming else req["receiver_name"]

                    if req["status"] == "pending":
                        status_tag = "Incoming Request" if is_incoming else "Sent (Pending)"
                    else:
                        status_tag = "Connected"

                    btn_label = f"{partner_name} (#{partner_id}) — {status_tag}"
                    if st.button(btn_label, key=f"sel_req_{req['id']}", use_container_width=True):
                        st.session_state.active_request_id = req["id"]
                        st.rerun()

        with chat_col:
            active_req_id = st.session_state.active_request_id
            active_req = next((r for r in my_all_requests if r["id"] == active_req_id), my_all_requests[0])
            st.session_state.active_request_id = active_req["id"]

            is_incoming = str(active_req["receiver_id"]) == my_uid
            partner_id = str(active_req["sender_id"]) if is_incoming else str(active_req["receiver_id"])
            partner_name = active_req["sender_name"] if is_incoming else active_req["receiver_name"]
            partner_initials = partner_id[-2:].upper() if len(partner_id) >= 2 else "ST"

            with st.container(border=True):
                st.markdown(
                    f'<div style="display:flex; justify-content:space-between; align-items:center; padding-bottom:12px; border-bottom:1px solid #f1f5f9; margin-bottom:14px;">'
                    f'<div style="display:flex; align-items:center; gap:12px;">'
                    f'<div class="rm-avatar" style="width:42px; height:42px; font-size:0.85rem;">{html.escape(partner_initials)}</div>'
                    f'<div>'
                    f'<div style="font-weight:800; font-size:0.98rem; color:#0f172a;">{html.escape(partner_name)} (ID #{html.escape(partner_id)})</div>'
                    f'<div style="font-size:0.75rem; color:#64748b;">{html.escape(active_req["location"])} • {html.escape(active_req["room"])}</div>'
                    f'</div>'
                    f'</div>'
                    f'<span style="background:#f5f3ff; color:#7c3aed; font-weight:700; font-size:0.72rem; padding:4px 10px; border-radius:9999px;">{active_req["score"]}% Match</span>'
                    f'</div>',
                    unsafe_allow_html=True
                )

                if active_req["status"] == "pending":
                    if is_incoming:
                        st.info(f"**{partner_name}** (Student ID #{partner_id}) wants to start a conversation with you. Accept below to unlock chat.")
                        c1, c2 = st.columns(2)
                        with c1:
                            if st.button("Accept & Start Chat", key=f"msg_acc_{active_req['id']}", type="primary", use_container_width=True):
                                active_req["status"] = "accepted"
                                st.rerun()
                        with c2:
                            if st.button("Decline Request", key=f"msg_dec_{active_req['id']}", type="secondary", use_container_width=True):
                                active_req["status"] = "declined"
                                st.session_state.active_request_id = None
                                st.rerun()
                    else:
                        st.warning(
                            f"Your conversation request to **{partner_name}** (ID #{partner_id}) is pending. "
                            f"When Student #{partner_id} logs in with their User ID, they will see this request and can accept or decline it."
                        )
                else:
                    thread = shared_store["messages"].get(active_req["id"], [])
                    bubbles_html = ""
                    for msg in thread:
                        safe_txt = html.escape(msg["text"])
                        safe_time = html.escape(msg["time"])
                        if str(msg["sender_id"]) == my_uid:
                            bubbles_html += (
                                f'<div class="rm-msg-row-me">'
                                f'<div class="rm-bubble-me">{safe_txt}<div class="rm-msg-time">You (#{html.escape(my_uid)}) • {safe_time}</div></div>'
                                f'</div>'
                            )
                        else:
                            bubbles_html += (
                                f'<div class="rm-msg-row-them">'
                                f'<div class="rm-bubble-them">{safe_txt}<div class="rm-msg-time">{html.escape(partner_name)} (#{html.escape(partner_id)}) • {safe_time}</div></div>'
                                f'</div>'
                            )

                    if not bubbles_html:
                        bubbles_html = '<div style="text-align:center; color:#94a3b8; font-size:0.82rem; padding:28px 0;">Conversation accepted! Send a message below to introduce yourself.</div>'

                    st.markdown(
                        f'<div style="max-height:320px; overflow-y:auto; padding:6px 4px 12px 4px;">{bubbles_html}</div>',
                        unsafe_allow_html=True
                    )

                    with st.form(key=f"chat_form_{active_req['id']}", clear_on_submit=True):
                        msg_col, send_col = st.columns([4.5, 1.2])
                        with msg_col:
                            outgoing_msg = st.text_input(
                                "Message",
                                placeholder=f"Write a message to {partner_name}...",
                                label_visibility="collapsed"
                            )
                        with send_col:
                            submitted = st.form_submit_button("Send", type="primary", use_container_width=True)

                        if submitted and outgoing_msg.strip():
                            now_str = datetime.datetime.now().strftime("%I:%M %p")
                            shared_store["messages"].setdefault(active_req["id"], []).append({
                                "sender_id": my_uid,
                                "text": outgoing_msg.strip(),
                                "time": now_str
                            })
                            st.rerun()
