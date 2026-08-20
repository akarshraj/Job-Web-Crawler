import os
import pandas as pd
import streamlit as st

# Configure premium UI layout properties
st.set_page_config(
    page_title="AI Agentic Career Matcher Matrix",
    page_icon="💼",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom header styling blocks
st.markdown("""
    <style>
    .main-title { font-size: 32px; font-weight: bold; color: #1F497D; margin-bottom: 5px; }
    .subtitle { font-size: 16px; color: #555555; margin-bottom: 25px; }
    </style>
""", unsafe_allow_html=True)

st.markdown('<div class="main-title">💼 AI Career Matcher & Aggregator</div>', unsafe_allow_html=True)
st.markdown('<div class="subtitle">Ranked analysis of local job boards cross-referenced against your master resume profile</div>', unsafe_allow_html=True)

REPORT_PATH = "Final_Job_Match_Report.xlsx"

# 1. Error state handling if data matrix is missing
if not os.path.exists(REPORT_PATH):
    st.info("📊 Data metrics file not detected yet.")
    st.warning(f"Please execute `python main_pipeline.py` in your workspace terminal first to compile data into '{REPORT_PATH}'.")
else:
    # 2. Ingest structured Excel sheet records
    df = pd.read_excel(REPORT_PATH)
    
    # --- Sidebar Filtering Panel ---
    st.sidebar.header("🎯 Match Filters")
    
    # Filter slider constraint mapping
    min_score = st.sidebar.slider(
        "Minimum Compatibility Score (%)", 
        min_value=0, max_value=100, value=40, step=5
    )
    
    # Keyword search overlay options
    search_query = st.sidebar.text_input("🔍 Search Company or Role Keywords").strip().lower()
    
    # Apply filtering matrices
    filtered_df = df[df["Match Score (%)"] >= min_score]
    
    if search_query:
        filtered_df = filtered_df[
            filtered_df["Company Name"].str.lower().str.contains(search_query) | 
            filtered_df["Identified Roles"].astype(str).str.lower().str.contains(search_query)
        ]
        
    # --- Display Summary Metrics ---
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Total Companies Tracked", len(df))
    with col2:
        st.metric("Hot Opportunities (>=75%)", len(df[df["Match Score (%)"] >= 75]))
    with col3:
        st.metric("Matches Displayed", len(filtered_df))

    st.markdown("---")
    
    # 3. Dynamic Interactive Record Rendering Loop
    if filtered_df.empty:
        st.info("No matching job tracking records met your active filter rules.")
    else:
        for idx, row in filtered_df.iterrows():
            score = int(row["Match Score (%)"])
            
            # Contextual border colors based on performance
            if score >= 75:
                accent_color = "#4CAF50" # Emerald Match
                tag_label = "🔥 HOT MATCH"
            elif score >= 40:
                accent_color = "#FFC107" # Warning Warm Match
                tag_label = "⚡ WARM OPPORTUNITY"
            else:
                accent_color = "#9E9E9E" # Cold Match
                tag_label = "❄️ LOW ALIGNMENT"
                
            # Render a card interface container
            with st.container():
                st.markdown(f"""
                    <div style="border-left: 5px solid {accent_color}; padding: 15px; margin-bottom: 20px; background-color: #F8F9FA; border-radius: 4px;">
                        <span style="background-color: {accent_color}; color: white; padding: 2px 8px; border-radius: 3px; font-size: 11px; font-weight: bold;">{tag_label}</span>
                        <h3 style="margin: 5px 0 2px 0; color: #1F497D;">{row['Company Name']} &nbsp;&middot;&nbsp; <span style="color: {accent_color};">{score}% Match Score</span></h3>
                        <p style="margin: 0; font-size: 14px; font-weight: bold; color: #333333;">📋 Discovered Roles: <span style="font-weight: normal; color: #555555;">{row['Identified Roles'] if pd.notna(row['Identified Roles']) else 'None Found'}</span></p>
                        <p style="margin: 8px 0; font-size: 13.5px; color: #444444; line-height: 1.4;">🤖 <b>AI Fit Summary:</b> {row['AI Fit Summary']}</p>
                    </div>
                """, unsafe_allow_html=True)
                
                # Inline action items tracking dashboard triggers
                btn_col1, btn_col2, _ = st.columns([1.5, 2, 6])
                with btn_col1:
                    if pd.notna(row["Careers Page Link"]):
                        st.link_button("🌐 Open Career Site", url=row["Careers Page Link"], use_container_width=True)
                with btn_col2:
                    if pd.notna(row["HR / LinkedIn Contact"]):
                        st.link_button("💼 Contact on LinkedIn", url=row["HR / LinkedIn Contact"], use_container_width=True)
                
                st.markdown("<br>", unsafe_allow_html=True)
