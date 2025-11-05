import streamlit as st
import time
import random
import os
import faiss
import numpy as np
import google.generativeai as genai
from sentence_transformers import SentenceTransformer
from dotenv import load_dotenv
import json

# --- Page Configuration ---
st.set_page_config(
    page_title="JioPay AI Support",
    page_icon="💎",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- Custom CSS for Enhanced UI ---
st.markdown("""
<style>
    /* Main color scheme - JioPay inspired */
    :root {
        --jio-blue: #0066CC;
        --jio-dark: #001F3F;
        --jio-light: #E6F2FF;
        --jio-accent: #0088FF;
    }
    
    /* Header styling */
    .main-header {
        background: linear-gradient(135deg, #0066CC 0%, #0088FF 100%);
        padding: 2rem;
        border-radius: 15px;
        margin-bottom: 2rem;
        box-shadow: 0 4px 6px rgba(0, 102, 204, 0.1);
    }
    
    .main-header h1 {
        color: white;
        font-size: 2.5rem;
        font-weight: 700;
        margin: 0;
        text-shadow: 2px 2px 4px rgba(0, 0, 0, 0.2);
    }
    
    .main-header p {
        color: rgba(255, 255, 255, 0.9);
        font-size: 1.1rem;
        margin-top: 0.5rem;
    }
    
    /* Sidebar styling */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #001F3F 0%, #003366 100%);
    }
    
    [data-testid="stSidebar"] .stSelectbox label {
        color: white !important;
        font-weight: 600;
    }
    
    /* Info boxes */
    .info-card {
        background: linear-gradient(135deg, #E6F2FF 0%, #CCE5FF 100%);
        padding: 1rem;
        border-radius: 10px;
        border-left: 4px solid #0066CC;
        margin: 1rem 0;
    }
    
    .info-card h3 {
        color: #0066CC;
        margin-top: 0;
        font-size: 1.2rem;
    }
    
    /* Chat message styling */
    .stChatMessage {
        border-radius: 15px;
        padding: 1rem;
        margin: 0.5rem 0;
        box-shadow: 0 2px 4px rgba(0, 0, 0, 0.05);
    }
    
    /* Source expander styling */
    .streamlit-expanderHeader {
        background: #F0F8FF;
        border-radius: 8px;
        font-weight: 600;
        color: #0066CC;
    }
    
    /* Button styling */
    .stButton > button {
        background: linear-gradient(135deg, #0066CC 0%, #0088FF 100%);
        color: white;
        border: none;
        border-radius: 8px;
        padding: 0.5rem 2rem;
        font-weight: 600;
        transition: all 0.3s ease;
    }
    
    .stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 12px rgba(0, 102, 204, 0.3);
    }
    
    /* Chat input styling */
    .stChatInput {
        border-radius: 25px;
    }
    
    /* Metrics styling */
    [data-testid="stMetricValue"] {
        color: #0066CC;
        font-size: 1.8rem;
        font-weight: 700;
    }
    
    /* Status indicators */
    .status-badge {
        display: inline-block;
        padding: 0.3rem 0.8rem;
        border-radius: 20px;
        font-size: 0.85rem;
        font-weight: 600;
        margin: 0.2rem;
    }
    
    .status-active {
        background: #D4EDDA;
        color: #155724;
    }
    
    .status-warning {
        background: #FFF3CD;
        color: #856404;
    }
    
    /* Footer styling */
    .footer {
        text-align: center;
        padding: 2rem;
        color: #666;
        font-size: 0.9rem;
        border-top: 1px solid #e0e0e0;
        margin-top: 3rem;
    }
    
    /* Spinner customization */
    .stSpinner > div {
        border-top-color: #0066CC !important;
    }
</style>
""", unsafe_allow_html=True)

# --- Path Setup ---
SCRIPT_DIR = os.path.dirname(__file__)
if SCRIPT_DIR == "": SCRIPT_DIR = "."
EMBEDDING_DIR = os.path.join(SCRIPT_DIR, 'embeddings')
CHUNK_DIR = os.path.join(SCRIPT_DIR, 'chunking')

# --- Constants (MODIFIED) ---
# Only keeping 'fixed' and 'recursive' strategies
CHUNK_STRATEGIES = ["fixed", "recursive"]
# Only keeping 'bge' and 'minilm' models
EMBEDDING_MODELS = ["bge", "minilm"]
TOP_K = 3

# --- Sidebar Configuration ---
with st.sidebar:
    st.markdown("### ⚙️ Configuration Panel")
    st.markdown("---")
    
    st.markdown("#### 📊 Chunking Strategy")
    selected_chunk_strategy = st.selectbox(
        "Select chunking method",
        options=CHUNK_STRATEGIES,
        # Ensure index is valid for the new list, defaulting to 'recursive'
        index=CHUNK_STRATEGIES.index("recursive"),
        help="Choose how documents are split into chunks"
    )
    
    st.markdown("#### 🧠 Embedding Model")
    selected_embedding_model = st.selectbox(
        "Select embedding model",
        options=EMBEDDING_MODELS,
        # Ensure index is valid for the new list, defaulting to 'bge'
        index=EMBEDDING_MODELS.index("bge"),
        help="Choose the model for generating embeddings"
    )
    
    st.markdown("---")
    
    # Model information (MODIFIED)
    st.markdown("### 📋 Model Info")
    model_info = {
        "bge": "BAAI BGE Small (133M params)",
        "minilm": "MiniLM L6 v2 (22M params)",
        # 'e5' is removed
    }
    st.info(f"**{selected_embedding_model.upper()}**: {model_info.get(selected_embedding_model, 'Unknown')}")
    
    st.markdown("---")
    
    # Quick stats
    st.markdown("### 📈 Session Stats")
    if "messages" in st.session_state:
        col1, col2 = st.columns(2)
        with col1:
            st.metric("Messages", len(st.session_state.messages))
        with col2:
            queries = len([m for m in st.session_state.messages if m["role"] == "user"])
            st.metric("Queries", queries)
    
    st.markdown("---")
    
    # Clear chat button
    if st.button("🗑️ Clear Chat History", use_container_width=True):
        st.session_state.messages = []
        st.rerun()
    
    st.markdown("---")
    st.markdown("### ℹ️ About")
    st.markdown("""
    This chatbot uses RAG (Retrieval Augmented Generation) to answer questions about JioPay services.
    
    **Features:**
    - 💬 Natural conversation
    - 📚 Source citations
    - 🔄 Real-time responses
    - 🎯 Context-aware answers
    """)

# --- Load API Key for Gemini ---
load_dotenv()
try:
    google_api_key = os.getenv("GOOGLE_API_KEY")
    genai.configure(api_key=google_api_key)
    generation_config = {"temperature": 0.7, "top_p": 1, "top_k": 1, "max_output_tokens": 2048}
    safety_settings = [
        {"category": c, "threshold": "BLOCK_MEDIUM_AND_ABOVE"}
        for c in ["HARM_CATEGORY_HARASSMENT", "HARM_CATEGORY_HATE_SPEECH",
                  "HARM_CATEGORY_SEXUALLY_EXPLICIT", "HARM_CATEGORY_DANGEROUS_CONTENT"]
    ]
    llm_model = genai.GenerativeModel(
        model_name="gemini-2.5-flash",
        generation_config=generation_config,
        safety_settings=safety_settings
    )
except Exception as e:
    st.error(f"⚠️ Error loading Gemini API key or model: {e}")
    llm_model = None

# --- Load Embedding Model ---
@st.cache_resource
def load_embedding_model(model_name):
    try:
        if model_name == "bge":
            model = SentenceTransformer('BAAI/bge-small-en-v1.5')
        elif model_name == "minilm":
            model = SentenceTransformer('all-MiniLM-L6-v2')
        # Removed the 'e5' model loading block
        else:
            raise ValueError(f"Unknown model name: {model_name}. Must be one of: bge, minilm.")
        return model
    except Exception as e:
        st.error(f"⚠️ Error loading embedding model {model_name}: {e}")
        return None

embedding_model = load_embedding_model(selected_embedding_model)

# --- Load FAISS Index and Metadata ---
@st.cache_resource
def load_faiss_index(strategy_name, model_name):
    index_basename = f"chunks_{strategy_name}_{model_name}"
    index_path = os.path.join(EMBEDDING_DIR, f"{index_basename}.faiss")
    map_path = os.path.join(EMBEDDING_DIR, f"{index_basename}.json")

    try:
        if not os.path.exists(index_path):
            st.error(f"⚠️ FAISS index file not found: {index_path}")
            st.warning(f"💡 Tip: Run `python embedder.py chunks_{strategy_name}.json {model_name}`")
            return None, None
        if not os.path.exists(map_path):
            st.error(f"⚠️ Metadata map file not found: {map_path}")
            return None, None

        index = faiss.read_index(index_path)
        with open(map_path, 'r', encoding='utf-8') as f:
            metadata_map = json.load(f)
        return index, metadata_map
    except Exception as e:
        st.error(f"⚠️ Error loading FAISS index: {e}")
        return None, None

faiss_index, metadata_map = load_faiss_index(selected_chunk_strategy, selected_embedding_model)

# --- RAG Backend Function ---
def get_rag_response(user_query, _embedding_model, _faiss_index, _metadata_map):
    if not _embedding_model or not _faiss_index or not _metadata_map or not llm_model:
        st.error("⚠️ RAG components not loaded. Cannot process query.")
        if not _faiss_index or not _metadata_map:
            st.warning(f"💡 Index/Map for '{selected_chunk_strategy} / {selected_embedding_model}' might be missing.")
        return "Sorry, I cannot process your request due to an internal error.", []

    try:
        query_embedding = _embedding_model.encode([user_query])[0]
        query_embedding_np = np.array([query_embedding]).astype('float32')

        distances, indices = _faiss_index.search(query_embedding_np, TOP_K)
        
        retrieved_chunks = []
        context_str = ""
        for i, idx in enumerate(indices[0]):
            if 0 <= idx < len(_metadata_map):
                chunk_data = _metadata_map[idx]
                retrieved_chunks.append(chunk_data)
                context_str += f"Source {i+1} ({chunk_data['metadata']['source_title']}):\n{chunk_data['content']}\n\n"
            
        if not retrieved_chunks:
            return "Sorry, I couldn't find relevant information.", []
            
        prompt = f"""You are a helpful and precise JioPay customer support assistant. Your task is to answer the user's question accurately based *only* on the provided context excerpts below.

        Follow these steps:
        1. Carefully read the user's question to understand what information is being asked for.
        2. Thoroughly read through all the provided context sources.
        3. Identify the specific sentences or paragraphs within the context that directly address the user's question.
        4. Synthesize these pieces of information into a concise and helpful answer.
        5. If the context explicitly contains the information, provide the answer.
        6. If the context does not contain information *directly relevant* to the question, respond exactly with: "Sorry, I don't have enough information to answer that based on the provided documents."
        7. Do not make assumptions or add information not present in the context.

        Context:
        {context_str}

        User Question: {user_query}

        Answer:"""
        
        response = llm_model.generate_content(prompt)
        llm_answer = response.text
        return llm_answer, retrieved_chunks

    except Exception as e:
        st.error(f"⚠️ Error during RAG processing: {e}")
        return "Sorry, an error occurred.", []

# --- Main UI ---
# Header
st.markdown("""
<div class="main-header">
    <h1>💎 JioPay AI Support Assistant</h1>
    <p>Your intelligent guide to JioPay services • Powered by advanced AI</p>
</div>
""", unsafe_allow_html=True)

# Status indicator
col1, col2, col3 = st.columns([2, 2, 1])
with col1:
    st.markdown(f'<span class="status-badge status-active">✓ {selected_chunk_strategy.title()} Chunking</span>', unsafe_allow_html=True)
with col2:
    st.markdown(f'<span class="status-badge status-active">✓ {selected_embedding_model.upper()} Embeddings</span>', unsafe_allow_html=True)
with col3:
    if faiss_index and metadata_map:
        st.markdown(f'<span class="status-badge status-active">✓ Ready</span>', unsafe_allow_html=True)
    else:
        st.markdown(f'<span class="status-badge status-warning">⚠ Loading</span>', unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# Initialize chat history
if "messages" not in st.session_state:
    st.session_state.messages = []
    # Welcome message
    st.session_state.messages.append({
        "role": "assistant",
        "content": "👋 Hello! I'm your JioPay AI assistant. I can help you with questions about JioPay services, features, transactions, and more. How can I assist you today?"
    })

# Display chat history
for message in st.session_state.messages:
    with st.chat_message(message["role"], avatar="💎" if message["role"] == "assistant" else "👤"):
        st.markdown(message["content"])
        if "citations" in message and message["citations"]:
            with st.expander("📚 View Sources"):
                for i, chunk in enumerate(message["citations"]):
                    meta = chunk.get('metadata', {})
                    title = meta.get('source_title', 'Unknown Title')
                    path = meta.get('source_path', '#')
                    st.markdown(f"**🔗 Source {i+1}: [{title}]({path})**")
                    st.caption(chunk.get('content', 'N/A'))
                    if i < len(message["citations"]) - 1:
                        st.markdown("---")

# Chat input
if prompt := st.chat_input("💬 Ask me anything about JioPay..."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    
    with st.chat_message("user", avatar="👤"):
        st.markdown(prompt)

    with st.chat_message("assistant", avatar="💎"):
        message_placeholder = st.empty()
        full_response = ""
        
        with st.spinner("🤔 Thinking..."):
            assistant_response, source_chunks = get_rag_response(
                prompt, embedding_model, faiss_index, metadata_map
            )
            
            # Streaming effect
            for word in assistant_response.split():
                full_response += word + " "
                time.sleep(0.03)
                message_placeholder.markdown(full_response + "▌")

        message_placeholder.markdown(full_response)
        
        # Display sources
        if source_chunks:
            with st.expander("📚 View Sources"):
                for i, chunk in enumerate(source_chunks):
                    meta = chunk.get('metadata', {})
                    title = meta.get('source_title', 'Unknown Title')
                    path = meta.get('source_path', '#')
                    st.markdown(f"**🔗 Source {i+1}: [{title}]({path})**")
                    st.caption(chunk.get('content', 'N/A'))
                    if i < len(source_chunks) - 1:
                        st.markdown("---")

    st.session_state.messages.append({
        "role": "assistant",
        "content": full_response,
        "citations": source_chunks
    })

# Footer
st.markdown("""
<div class="footer">
    <p>💎 <strong>JioPay AI Support</strong> | Powered by Gemini & Advanced RAG Technology</p>
    <p style="font-size: 0.8rem; color: #999;">Making financial services accessible and intelligent</p>
</div>
""", unsafe_allow_html=True)
