#!/usr/bin/env python3
"""
Streamlit API Key Manager UI

Beautiful web interface to manage API keys securely.

Install: pip install streamlit python-dotenv
Run: streamlit run streamlit_api_manager.py
"""

import streamlit as st
from api_key_manager import APIKeyManager
import json

# Page config
st.set_page_config(
    page_title="API Key Manager",
    page_icon="🔑",
    layout="wide",
)

st.title("🔑 API Key Manager")
st.markdown("Securely manage your API keys for Claude, Gemini, and GitHub.")

# Initialize manager
manager = APIKeyManager()

# ============================================================================
# TABS
# ============================================================================

tab1, tab2, tab3, tab4 = st.tabs(["📋 Manage Keys", "✅ Validate Key", "📊 Status", "📖 Guide"])

# ============================================================================
# TAB 1: MANAGE KEYS
# ============================================================================

with tab1:
    st.header("Manage Your API Keys")

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Add / Update Key")

        key_name = st.selectbox(
            "Select Key Type",
            ["ANTHROPIC_API_KEY", "GEMINI_API_KEY", "GITHUB_TOKEN"],
            key="add-key-type"
        )

        key_value = st.text_input(
            f"Enter {key_name}",
            type="password",
            placeholder="Paste your API key here",
        )

        if st.button("💾 Save Key", use_container_width=True, type="primary"):
            if key_value.strip():
                manager.set_key(key_name, key_value)
                st.success(f"✅ {key_name} saved successfully!")
                st.rerun()
            else:
                st.error("❌ Key cannot be empty")

    with col2:
        st.subheader("Manage Existing Keys")

        # Show current keys status
        status = manager.get_all_keys_status()

        for key_name, info in status.items():
            col_key, col_delete = st.columns([3, 1])

            with col_key:
                if info["set"]:
                    st.success(f"✓ {key_name}: {info['masked']}")
                else:
                    st.info(f"✗ {key_name}: Not set")

            with col_delete:
                if info["set"]:
                    if st.button("🗑️", key=f"delete-{key_name}", help="Delete this key"):
                        manager.delete_key(key_name)
                        st.success(f"✅ {key_name} deleted")
                        st.rerun()

# ============================================================================
# TAB 2: VALIDATE KEY
# ============================================================================

with tab2:
    st.header("Validate API Key")
    st.markdown("Test if your API key works by making a real API call.")

    key_to_validate = st.selectbox(
        "Select key to validate",
        ["ANTHROPIC_API_KEY", "GEMINI_API_KEY"],
        key="validate-key-type"
    )

    if st.button("🔍 Validate Key", use_container_width=True, type="primary"):
        if not manager.is_key_set(key_to_validate):
            st.error(f"❌ {key_to_validate} is not set")
        else:
            with st.spinner("Testing API key..."):
                result = manager.validate_key(key_to_validate)

            if result["valid"]:
                st.success("✅ API Key is Valid!")
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("Model", result.get("model", "N/A"))
                with col2:
                    st.metric("Input Tokens", result["usage"]["input_tokens"])
                with col3:
                    st.metric("Output Tokens", result["usage"]["output_tokens"])
            else:
                st.error(f"❌ Validation Failed")
                st.error(f"Error: {result['error']}")

# ============================================================================
# TAB 3: STATUS
# ============================================================================

with tab3:
    st.header("API Key Status")

    status = manager.get_all_keys_status()

    col1, col2, col3 = st.columns(3)

    # Count keys set
    keys_set = sum(1 for info in status.values() if info["set"])
    total_keys = len(status)

    with col1:
        st.metric("Keys Set", f"{keys_set}/{total_keys}")

    with col2:
        st.metric("Anthropic Ready", "✅" if manager.is_key_set("ANTHROPIC_API_KEY") else "❌")

    with col3:
        st.metric("Gemini Ready", "✅" if manager.is_key_set("GEMINI_API_KEY") else "❌")

    st.divider()

    st.subheader("Detailed Status (JSON)")
    st.json(status)

    st.divider()

    st.subheader(".env File Status")
    env_path = manager.env_file
    if env_path.exists():
        st.success(f"✓ .env file exists at: {env_path.absolute()}")
        with st.expander("Show .env file content"):
            content = env_path.read_text()
            # Mask keys in display
            masked_content = content
            for key in ["ANTHROPIC_API_KEY", "GEMINI_API_KEY", "GITHUB_TOKEN"]:
                if key in content:
                    masked_content = masked_content.replace(
                        content.split(f"{key}=")[1].split("\n")[0] if f"{key}=" in content else "",
                        "sk-xxxx...xxxx"
                    )
            st.code(masked_content, language="bash")
    else:
        st.warning(f"⚠️ .env file not found at: {env_path.absolute()}")
        st.info("Create a .env file by copying .env.example and filling in your keys")

# ============================================================================
# TAB 4: GUIDE
# ============================================================================

with tab4:
    st.header("📖 How to Use API Key Manager")

    st.subheader("Step 1: Get Your API Keys")

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("""
        **Claude (Anthropic)**
        1. Go to https://console.anthropic.com/keys
        2. Click "Create API Key"
        3. Copy the key
        4. Come back here and paste it
        """)

    with col2:
        st.markdown("""
        **Gemini (Google)**
        1. Go to https://aistudio.google.com/app/apikeys
        2. Click "+ Create API Key"
        3. Copy the key
        4. Come back here and paste it
        """)

    st.divider()

    st.subheader("Step 2: Add Keys Here")
    st.markdown("""
    1. Go to **📋 Manage Keys** tab
    2. Select the key type
    3. Paste your API key
    4. Click **Save Key**
    """)

    st.divider()

    st.subheader("Step 3: Validate Keys")
    st.markdown("""
    1. Go to **✅ Validate Key** tab
    2. Select a key
    3. Click **Validate Key**
    4. See if it works!
    """)

    st.divider()

    st.subheader("Step 4: Use in Your Scripts")
    st.markdown("""
    Your keys are stored in `.env` file (local, never uploaded).

    Now you can run:
    ```bash
    python claude_h1_logistics.py
    python claude_h2_insurance.py
    streamlit run streamlit_ui.py
    ```

    Keys are automatically loaded from `.env` file!
    """)

    st.divider()

    st.subheader("🔒 Security Notes")
    st.markdown("""
    ✅ **What We Do:**
    - Keys stored in `.env` file (local only)
    - `.env` is in `.gitignore` (never uploaded to git)
    - Keys are masked in the UI
    - No keys logged or sent anywhere

    ❌ **Don't:**
    - Commit `.env` file to git
    - Share your API keys
    - Put keys in source code
    - Upload `.env` to public repos

    ✅ **Best Practice:**
    - Copy `.env.example` to `.env`
    - Only you add your real keys
    - Keep `.env` in `.gitignore`
    """)

# ============================================================================
# SIDEBAR
# ============================================================================

with st.sidebar:
    st.header("⚙️ Settings")

    if st.button("🔄 Reload Keys", use_container_width=True):
        manager.load_keys()
        st.rerun()

    st.divider()

    st.markdown("""
    **Quick Links:**
    - [Claude API Console](https://console.anthropic.com/keys)
    - [Gemini API Studio](https://aistudio.google.com/app/apikeys)
    - [GitHub Tokens](https://github.com/settings/tokens)
    """)
