import streamlit as st
import db
import engine
from email_checker import get_gmail_service, list_recent_messages

# Set up the webpage configuration
st.set_page_config(page_title="Hermes Command Center", layout="wide", page_icon="🏢")

# --- CUSTOM PREMIUM CSS FOR DESIGN EXCELLENCE ---
st.markdown("""
<style>
    /* Google Font Import */
    @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600;800&family=Inter:wght@300;400;600&display=swap');
    
    /* Global Styles */
    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }
    
    h1, h2, h3 {
        font-family: 'Outfit', sans-serif;
        font-weight: 700;
        color: #F8FAFC !important;
    }
    
    /* Header Container Gradient */
    .header-box {
        background: linear-gradient(135deg, #1E1B4B 0%, #311042 50%, #0F172A 100%);
        padding: 2.5rem;
        border-radius: 16px;
        margin-bottom: 2rem;
        border: 1px solid rgba(255, 255, 255, 0.08);
        box-shadow: 0 10px 30px rgba(0, 0, 0, 0.4);
    }
    .header-title {
        font-size: 2.5rem;
        margin: 0;
        background: linear-gradient(to right, #EC4899, #8B5CF6);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }
    .header-subtitle {
        color: #94A3B8;
        margin-top: 0.5rem;
        font-size: 1.1rem;
    }
    
    /* Status Badge */
    .status-badge {
        display: inline-flex;
        align-items: center;
        padding: 6px 14px;
        border-radius: 9999px;
        font-size: 13px;
        font-weight: 600;
        background-color: rgba(16, 185, 129, 0.12);
        color: #34D399;
        border: 1px solid rgba(16, 185, 129, 0.25);
    }
    
    /* Glassmorphism Cards */
    .glass-card {
        background: rgba(15, 23, 42, 0.6);
        backdrop-filter: blur(12px);
        -webkit-backdrop-filter: blur(12px);
        border: 1px solid rgba(255, 255, 255, 0.05);
        border-radius: 16px;
        padding: 24px;
        margin-bottom: 24px;
        box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.25);
    }
    
    /* Tab Navigation Improvements */
    .stTabs [data-baseweb="tab-list"] {
        gap: 16px;
        border-bottom: 1px solid rgba(255, 255, 255, 0.08);
        margin-bottom: 1.5rem;
    }
    .stTabs [data-baseweb="tab"] {
        height: 48px;
        font-size: 15px;
        font-weight: 600;
        border-radius: 8px 8px 0 0;
        color: #94A3B8;
        transition: all 0.25s ease;
    }
    .stTabs [data-baseweb="tab"]:hover {
        color: #F8FAFC;
        background-color: rgba(255, 255, 255, 0.03);
    }
    .stTabs [aria-selected="true"] {
        color: #8B5CF6 !important;
        border-bottom: 2px solid #8B5CF6 !important;
    }
    
    /* Styled Chat Message Blocks */
    .stChatMessage {
        border-radius: 12px !important;
        padding: 16px !important;
        margin-bottom: 12px !important;
        border: 1px solid rgba(255, 255, 255, 0.05) !important;
    }
    
    /* Action Buttons styling override */
    div.stButton > button {
        background: linear-gradient(135deg, #EC4899 0%, #8B5CF6 100%) !important;
        color: #FFFFFF !important;
        border: none !important;
        padding: 10px 24px !important;
        font-weight: 600 !important;
        border-radius: 8px !important;
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1) !important;
        box-shadow: 0 4px 15px rgba(139, 92, 246, 0.25) !important;
    }
    div.stButton > button:hover {
        transform: translateY(-1px) !important;
        box-shadow: 0 6px 20px rgba(139, 92, 246, 0.45) !important;
    }
</style>
""", unsafe_allow_html=True)

# Custom Gradient Header Card
st.markdown("""
<div class="header-box">
    <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap;">
        <div>
            <h1 class="header-title">🏢 Hermes Command Center</h1>
            <div class="header-subtitle">Your unified real estate intelligence and client pipeline dashboard.</div>
        </div>
        <div class="status-badge">
            <span style="height: 8px; width: 8px; background-color: #10B981; border-radius: 50%; display: inline-block; margin-right: 8px;"></span>
            Active System Connection
        </div>
    </div>
</div>
""", unsafe_allow_html=True)

# --- CREATE TABS FOR CLEAN NAVIGATION ---
tab1, tab2 = st.tabs(["🗞️ Morning Intelligence", "💬 Client Communications"])

# ==========================================
# TAB 1: THE HERMES DAILY BRIEFING
# ==========================================
with tab1:
    st.markdown('<div class="glass-card">', unsafe_allow_html=True)
    st.header("Morning Intelligence Briefing")
    st.write("Click below to have Hermes compile today's emails and live web market data.")
    
    if st.button("Generate Daily Briefing", type="primary"):
        with st.spinner("Hermes is currently scanning your inbox and the live web..."):
            try:
                service = get_gmail_service()
                daily_briefing = list_recent_messages(service)
                st.success("Intelligence gathered successfully.")
                st.info(daily_briefing)
            except Exception as e:
                st.error(f"Hermes encountered an error: {e}")
    st.markdown('</div>', unsafe_allow_html=True)

# ==========================================
# TAB 2: CLIENT COMMUNICATIONS & CRM
# ==========================================
with tab2:
    st.markdown('<div class="glass-card">', unsafe_allow_html=True)
    st.header("Active Conversations")
    
    # Query distinct client phone numbers dynamically from Supabase
    available_phones = db.get_unique_client_phones()
    target_phone = st.selectbox(
        "Select Client Phone Number",
        available_phones
    )

    if target_phone:
        st.subheader(f"Chat History for {target_phone}")
        
        # 1. Fetch the sliding window history from our database
        chat_history = db.get_recent_messages(target_phone)
        
        # 2. Display the conversation history cleanly in the UI
        for msg in chat_history:
            if msg["role"] == "user":
                with st.chat_message("user"):
                    st.write(msg["content"])
            else:
                with st.chat_message("assistant"):
                    st.write(msg["content"])
                    
        st.markdown("---")
        st.subheader("🤖 Pending AI Response Draft")
        
        # 3. Use the last message from the user to generate a live draft
        last_message = chat_history[-1]["content"] if chat_history else ""
        
        if last_message:
            with st.spinner("AI is generating a functional draft..."):
                ai_draft = engine.draft_reply(last_message)
            
            editable_draft = st.text_area("Review and Edit Draft:", value=ai_draft, height=200)
            
            # Layout action buttons side-by-side
            col1, col2 = st.columns(2)
            with col1:
                # Added a unique key to prevent Streamlit button conflicts
                if st.button("🚀 Approve & Send via WhatsApp", type="primary", key="send_wa"):
                    st.success("Message approved! Saving to database...")
                    db.save_message(target_phone, "assistant", editable_draft)
                    st.rerun() 
            with col2:
                if st.button("🔄 Regenerate Draft", key="regen_draft"):
                    st.rerun()
    st.markdown('</div>', unsafe_allow_html=True)
                    