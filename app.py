# app.py
"""
NutriAI - Interface Premium com Dashboard Completo
Versão TCC: 4.1 - Híbrida (Premium + Funcional)
"""

import os
import logging
import streamlit as st
from pathlib import Path
from typing import List, Dict
import time
from datetime import datetime
from functools import lru_cache

import config
from document_manager import DocumentManager, initialize_document_manager
from rag_chain import GroundedRAGChain, initialize_grounded_rag_chain
from user_profile import UserProfile
from health_calculator import HealthCalculator
from logger_system import get_conversation_logger

# Configuração da página
st.set_page_config(
    page_title="NutriAI - Seu Assistente Nutricional Inteligente",
    page_icon="🥗",
    layout="wide",
    initial_sidebar_state="expanded"
)

# CSS PREMIUM HÍBRIDO
st.markdown("""
<style>
    /* ====================================================================
       IMPORTAR FONTES MODERNAS
       ==================================================================== */
    @import url('https://fonts.googleapis.com/css2?family=Poppins:wght@300;400;500;600;700&family=Inter:wght@300;400;500;600&display=swap');
    
    /* ====================================================================
       VARIÁVEIS DE TEMA
       ==================================================================== */
    :root {
        --bg-primary: #FFFFFF;
        --bg-secondary: #F7F9FC;
        --bg-card: #FFFFFF;
        --text-primary: #1A202C;
        --text-secondary: #4A5568;
        --text-muted: #718096;
        --accent-gradient: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        --accent-color: #667eea;
        --accent-light: #E9D8FD;
        --success: #48BB78;
        --warning: #ED8936;
        --error: #F56565;
        --border: #E2E8F0;
        --shadow: 0 10px 40px rgba(0, 0, 0, 0.08);
        --shadow-hover: 0 20px 60px rgba(0, 0, 0, 0.12);
    }
    
    /* Modo Dark */
    @media (prefers-color-scheme: dark) {
        :root {
            --bg-primary: #0F172A;
            --bg-secondary: #1E293B;
            --bg-card: #1E293B;
            --text-primary: #F1F5F9;
            --text-secondary: #CBD5E1;
            --text-muted: #94A3B8;
            --accent-color: #818CF8;
            --accent-light: #312E81;
            --success: #34D399;
            --warning: #FBBF24;
            --error: #F87171;
            --border: #334155;
            --shadow: 0 10px 40px rgba(0, 0, 0, 0.3);
            --shadow-hover: 0 20px 60px rgba(0, 0, 0, 0.4);
        }
    }
    
    .stApp {
        background: var(--bg-primary);
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    }
    
    /* ====================================================================
       HERO HEADER ANIMADO
       ==================================================================== */
    .hero-header {
        background: var(--accent-gradient);
        padding: 2.5rem 2rem;
        border-radius: 20px;
        text-align: center;
        margin-bottom: 2rem;
        box-shadow: var(--shadow);
        position: relative;
        overflow: hidden;
        animation: slideDown 0.6s ease-out;
    }
    
    .hero-header::before {
        content: '';
        position: absolute;
        top: -50%;
        left: -50%;
        width: 200%;
        height: 200%;
        background: linear-gradient(45deg, transparent, rgba(255,255,255,0.1), transparent);
        animation: shimmer 3s infinite;
    }
    
    .hero-header h1 {
        color: white;
        font-family: 'Poppins', sans-serif;
        font-size: 2.2rem;
        font-weight: 700;
        margin: 0;
        text-shadow: 0 2px 10px rgba(0,0,0,0.2);
        position: relative;
        z-index: 1;
    }
    
    .hero-header p {
        color: rgba(255,255,255,0.95);
        font-size: 1rem;
        margin: 0.75rem 0 0 0;
        font-weight: 400;
        position: relative;
        z-index: 1;
    }
    
    .badge-container {
        margin-top: 1.25rem;
        position: relative;
        z-index: 1;
    }
    
    .badge {
        display: inline-block;
        background: rgba(255,255,255,0.2);
        backdrop-filter: blur(10px);
        border: 1px solid rgba(255,255,255,0.3);
        color: white;
        padding: 0.4rem 1.2rem;
        border-radius: 50px;
        font-size: 0.8rem;
        font-weight: 600;
        margin: 0.25rem;
        transition: all 0.3s ease;
    }
    
    .badge:hover {
        transform: translateY(-2px);
        background: rgba(255,255,255,0.3);
    }
    
    /* ====================================================================
       SIDEBAR PREMIUM
       ==================================================================== */
    [data-testid="stSidebar"] {
        background: var(--bg-secondary) !important;
        border-right: 1px solid var(--border) !important;
    }
    
    [data-testid="stSidebar"] > div {
        padding: 1.5rem 1rem !important;
    }
    
    /* Card do sidebar */
    .sidebar-card {
        background: var(--bg-card);
        border-radius: 16px;
        padding: 1.25rem;
        margin-bottom: 1rem;
        border: 1px solid var(--border);
        box-shadow: 0 2px 8px rgba(0,0,0,0.05);
        transition: all 0.3s ease;
        animation: fadeIn 0.4s ease-out;
    }
    
    .sidebar-card:hover {
        box-shadow: var(--shadow);
        transform: translateY(-2px);
    }
    
    .sidebar-card h3 {
        color: var(--text-primary) !important;
        font-size: 1rem;
        font-weight: 600;
        margin: 0 0 0.75rem 0;
        display: flex;
        align-items: center;
        gap: 0.5rem;
    }
    
    .sidebar-card p {
        color: var(--text-secondary) !important;
        font-size: 0.9rem;
        margin: 0.25rem 0;
        line-height: 1.5;
    }
    
    .sidebar-card strong {
        color: var(--accent-color);
    }
    
    /* Tema selector */
    .theme-selector {
        background: var(--bg-card);
        padding: 1rem;
        border-radius: 12px;
        border: 1px solid var(--border);
        margin-bottom: 1rem;
    }
    
    /* ====================================================================
       CHAT MESSAGES COM GLASSMORPHISM
       ==================================================================== */
    .stChatMessage {
        background: var(--bg-card) !important;
        border: 1px solid var(--border) !important;
        border-radius: 20px !important;
        padding: 1.5rem !important;
        margin-bottom: 1rem !important;
        box-shadow: var(--shadow) !important;
        backdrop-filter: blur(10px) !important;
        animation: messageSlide 0.4s ease-out !important;
        transition: all 0.3s ease !important;
    }
    
    .stChatMessage:hover {
        box-shadow: var(--shadow-hover) !important;
        transform: translateY(-2px) !important;
    }
    
    /* Mensagem do usuário */
    .stChatMessage[data-testid*="user-message"] {
        background: linear-gradient(135deg, rgba(102, 126, 234, 0.1) 0%, rgba(118, 75, 162, 0.1) 100%) !important;
        border-left: 4px solid var(--accent-color) !important;
    }
    
    /* Mensagem do assistente */
    .stChatMessage[data-testid*="assistant-message"] {
        background: var(--bg-card) !important;
        border-left: 4px solid var(--success) !important;
    }
    
    .stChatMessage p,
    .stChatMessage div,
    .stChatMessage span {
        color: var(--text-primary) !important;
        line-height: 1.7;
        font-size: 1rem;
    }
    
    .stChatMessage strong {
        color: var(--accent-color);
        font-weight: 600;
    }
    
    .stChatMessage a {
        color: var(--accent-color) !important;
        text-decoration: none;
        border-bottom: 1px solid var(--accent-color);
        transition: all 0.3s ease;
    }
    
    .stChatMessage a:hover {
        opacity: 0.8;
    }
    
    /* ====================================================================
       INPUT DE CHAT MODERNO
       ==================================================================== */
    .stChatInputContainer {
        background: var(--bg-card) !important;
        border: 2px solid var(--border) !important;
        border-radius: 50px !important;
        box-shadow: var(--shadow) !important;
        padding: 0.5rem !important;
        transition: all 0.3s ease !important;
    }
    
    .stChatInputContainer:focus-within {
        border-color: var(--accent-color) !important;
        box-shadow: 0 0 0 4px rgba(102, 126, 234, 0.1) !important;
    }
    
    .stChatInput textarea {
        background: transparent !important;
        color: var(--text-primary) !important;
        border: none !important;
        font-size: 1rem !important;
        padding: 0.75rem 1.5rem !important;
    }
    
    .stChatInput textarea::placeholder {
        color: var(--text-muted) !important;
    }
    
    .stChatInput button {
        background: var(--accent-gradient) !important;
        border: none !important;
        border-radius: 50% !important;
        width: 40px !important;
        height: 40px !important;
        transition: all 0.3s ease !important;
    }
    
    .stChatInput button:hover {
        transform: scale(1.1) rotate(15deg) !important;
        box-shadow: 0 5px 15px rgba(102, 126, 234, 0.4) !important;
    }
    
    /* ====================================================================
       EXPANDERS (FONTES CIENTÍFICAS)
       ==================================================================== */
    .streamlit-expanderHeader {
        background: var(--bg-card) !important;
        color: var(--text-primary) !important;
        border: 1px solid var(--border) !important;
        border-radius: 12px !important;
        padding: 1rem !important;
        font-weight: 600 !important;
        transition: all 0.3s ease !important;
    }
    
    .streamlit-expanderHeader:hover {
        background: var(--accent-light) !important;
        border-color: var(--accent-color) !important;
        transform: translateX(5px) !important;
    }
    
    .streamlit-expanderContent {
        background: var(--bg-card) !important;
        border: 1px solid var(--border) !important;
        border-radius: 12px !important;
        padding: 1.5rem !important;
        margin-top: 0.5rem !important;
        animation: expandDown 0.3s ease-out !important;
    }
    
    .streamlit-expanderContent p,
    .streamlit-expanderContent div {
        color: var(--text-primary) !important;
    }
    
    /* ====================================================================
       FONTES CIENTÍFICAS
       ==================================================================== */
    .source-card {
        background: var(--bg-card);
        border: 1px solid var(--border);
        border-radius: 12px;
        padding: 1rem;
        margin-bottom: 0.75rem;
        transition: all 0.3s ease;
        border-left: 4px solid var(--accent-color);
    }
    
    .source-card:hover {
        box-shadow: var(--shadow);
        transform: translateX(5px);
        border-left-width: 6px;
    }
    
    .source-card strong {
        color: var(--accent-color);
        font-size: 0.9rem;
    }
    
    .source-card small {
        color: var(--text-muted);
        font-size: 0.85rem;
    }
    
    /* ====================================================================
       BADGES DE STATUS
       ==================================================================== */
    .status-badge {
        display: inline-flex;
        align-items: center;
        gap: 0.5rem;
        padding: 0.5rem 1rem;
        border-radius: 50px;
        font-size: 0.875rem;
        font-weight: 600;
        margin: 0.5rem 0;
        animation: fadeIn 0.4s ease-out;
    }
    
    .status-success {
        background: linear-gradient(135deg, #48BB78, #38A169);
        color: white;
        box-shadow: 0 4px 12px rgba(72, 187, 120, 0.3);
    }
    
    .status-warning {
        background: linear-gradient(135deg, #ED8936, #DD6B20);
        color: white;
        box-shadow: 0 4px 12px rgba(237, 137, 54, 0.3);
    }
    
    .status-info {
        background: linear-gradient(135deg, #667eea, #764ba2);
        color: white;
        box-shadow: 0 4px 12px rgba(102, 126, 234, 0.3);
    }
    
    /* ====================================================================
       BOTÕES MODERNOS
       ==================================================================== */
    .stButton button {
        background: var(--accent-gradient) !important;
        color: white !important;
        border: none !important;
        border-radius: 12px !important;
        padding: 0.75rem 1.5rem !important;
        font-weight: 600 !important;
        font-size: 0.95rem !important;
        transition: all 0.3s ease !important;
        box-shadow: 0 4px 12px rgba(102, 126, 234, 0.3) !important;
    }
    
    .stButton button:hover {
        transform: translateY(-3px) !important;
        box-shadow: 0 8px 20px rgba(102, 126, 234, 0.4) !important;
    }
    
    .stButton button:active {
        transform: translateY(-1px) !important;
    }
    
    /* ====================================================================
       MÉTRICAS (SIDEBAR)
       ==================================================================== */
    .metric-row {
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding: 0.5rem 0;
        border-bottom: 1px solid var(--border);
    }
    
    .metric-row:last-child {
        border-bottom: none;
    }
    
    .metric-label {
        color: var(--text-secondary);
        font-size: 0.9rem;
    }
    
    .metric-value {
        color: var(--accent-color);
        font-weight: 600;
        font-size: 1rem;
    }
    
    /* ====================================================================
       ALERTAS
       ==================================================================== */
    .stAlert {
        background: var(--bg-card) !important;
        border: 1px solid var(--border) !important;
        border-radius: 16px !important;
        padding: 1.5rem !important;
        border-left: 4px solid var(--accent-color) !important;
        animation: slideIn 0.4s ease-out !important;
    }
    
    .stAlert p {
        color: var(--text-primary) !important;
    }
    
    /* ====================================================================
       PROGRESS BAR
       ==================================================================== */
    .stProgress > div > div {
        background: var(--accent-gradient) !important;
        border-radius: 50px !important;
        height: 8px !important;
    }
    
    .stProgress > div {
        background: var(--border) !important;
        border-radius: 50px !important;
    }
    
    /* ====================================================================
       ANIMAÇÕES
       ==================================================================== */
    @keyframes slideDown {
        from {
            opacity: 0;
            transform: translateY(-30px);
        }
        to {
            opacity: 1;
            transform: translateY(0);
        }
    }
    
    @keyframes slideIn {
        from {
            opacity: 0;
            transform: translateX(-30px);
        }
        to {
            opacity: 1;
            transform: translateX(0);
        }
    }
    
    @keyframes messageSlide {
        from {
            opacity: 0;
            transform: translateY(20px) scale(0.95);
        }
        to {
            opacity: 1;
            transform: translateY(0) scale(1);
        }
    }
    
    @keyframes fadeIn {
        from { opacity: 0; }
        to { opacity: 1; }
    }
    
    @keyframes expandDown {
        from {
            opacity: 0;
            max-height: 0;
        }
        to {
            opacity: 1;
            max-height: 500px;
        }
    }
    
    @keyframes shimmer {
        0% {
            transform: translateX(-100%) translateY(-100%) rotate(45deg);
        }
        100% {
            transform: translateX(100%) translateY(100%) rotate(45deg);
        }
    }
    
    /* ====================================================================
       SCROLLBAR
       ==================================================================== */
    ::-webkit-scrollbar {
        width: 10px;
        height: 10px;
    }
    
    ::-webkit-scrollbar-track {
        background: var(--bg-secondary);
        border-radius: 10px;
    }
    
    ::-webkit-scrollbar-thumb {
        background: var(--accent-gradient);
        border-radius: 10px;
    }
    
    ::-webkit-scrollbar-thumb:hover {
        background: var(--accent-color);
    }
    
    /* ====================================================================
       RESPONSIVIDADE
       ==================================================================== */
    @media (max-width: 768px) {
        .hero-header {
            padding: 2rem 1rem;
            border-radius: 16px;
        }
        
        .hero-header h1 {
            font-size: 1.75rem;
        }
        
        .stChatMessage {
            padding: 1rem !important;
        }
        
        .sidebar-card {
            padding: 1rem;
        }
    }
</style>
""", unsafe_allow_html=True)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def initialize_session_state():
    """Inicializa variáveis de sessão"""
    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []
    if "doc_manager" not in st.session_state:
        st.session_state.doc_manager = None
    if "rag_chain" not in st.session_state:
        st.session_state.rag_chain = None
    if "user_profile" not in st.session_state:
        st.session_state.user_profile = UserProfile()
    if "conversation_logger" not in st.session_state:
        st.session_state.conversation_logger = get_conversation_logger()
    if "documents_loaded" not in st.session_state:
        st.session_state.documents_loaded = False
    if "rag_initialized" not in st.session_state:
        st.session_state.rag_initialized = False
    if "onboarding_step" not in st.session_state:
        st.session_state.onboarding_step = 0
    if "show_validation_details" not in st.session_state:
        st.session_state.show_validation_details = False
    if "processing" not in st.session_state:
        st.session_state.processing = False
    if "grounded_mode_info_shown" not in st.session_state:
        st.session_state.grounded_mode_info_shown = False

@lru_cache(maxsize=128)
def cached_rag_init():
    return initialize_grounded_rag_chain()

def initialize_rag_on_startup():
    """Inicializa o RAG automaticamente"""
    if st.session_state.rag_initialized:
        return True
    
    try:
        vectorstore_path = Path(config.VECTORSTORE_PATH)
        
        if vectorstore_path.exists():
            logger.info("✓ Vector store curado já existe")
            st.session_state.documents_loaded = True
            st.session_state.rag_initialized = True
            return True
        
        doc_path = Path(config.DOCUMENTS_PATH)
        if not doc_path.exists() or not list(doc_path.glob("*.pdf")):
            logger.warning("⚠️ Nenhum documento encontrado")
            return False
        
        progress_text = st.empty()
        progress_bar = st.progress(0)
        
        progress_text.markdown("🔄 **Carregando documentos científicos...**")
        progress_bar.progress(20)
        
        st.session_state.doc_manager = initialize_document_manager()
        documents = st.session_state.doc_manager.load_documents_from_directory(
            str(doc_path), 
            validate_curation=True
        )
        
        progress_text.markdown("⚙️ **Processando documentos...**")
        progress_bar.progress(50)
        
        if documents:
            processed_docs = st.session_state.doc_manager.process_documents(documents)
            
            progress_text.markdown("💾 **Indexando no vector store...**")
            progress_bar.progress(80)
            
            st.session_state.doc_manager.create_vectorstore(processed_docs)
            st.session_state.documents_loaded = True
            st.session_state.rag_initialized = True
            
            progress_bar.progress(100)
            progress_text.markdown("✅ **Sistema pronto!**")
            time.sleep(1)
            progress_text.empty()
            progress_bar.empty()
            
            logger.info(f"✓ {len(documents)} documentos curados indexados")
            return True
        
        return False
    
    except Exception as e:
        logger.error(f"Erro ao inicializar RAG: {e}")
        st.error(f"❌ Erro: {str(e)}")
        return False

def load_rag_chain():
    """Carrega a cadeia RAG grounded"""
    if st.session_state.rag_chain is None:
        try:
            st.session_state.rag_chain = cached_rag_init()
        except Exception as e:
            logger.error(f"Erro ao inicializar RAGChain: {e}")
            st.error(f"❌ Erro ao inicializar RAG: {str(e)}")

def render_hero_header():
    """Renderiza header principal animado"""
    st.markdown("""
    <div class="hero-header">
        <h1>🥗 NutriAI</h1>
        <p>Seu assistente nutricional baseado em evidências científicas</p>
        <div class="badge-container">
            <span class="badge">🔬 Grounded-Only</span>
            <span class="badge">✅ Validação Ativa</span>
            <span class="badge">📚 Base Científica</span>
        </div>
    </div>
    """, unsafe_allow_html=True)

def render_dashboard():
    """Renderiza sidebar com dashboard"""
    with st.sidebar:
        # Seletor de tema
        st.markdown('<div class="sidebar-card">', unsafe_allow_html=True)
        st.markdown("### 🎨 Configurações")
        theme = st.selectbox(
            "Tema",
            ["🔄 Automático", "🌙 Dark", "☀️ Light"],
            label_visibility="collapsed"
        )
        st.markdown('</div>', unsafe_allow_html=True)
        
        # Perfil do usuário
        profile = st.session_state.user_profile
        info = profile.get_info()
        
        st.markdown(f"""
        <div class="sidebar-card">
            <h3>👤 Seu Perfil</h3>
            <p><strong>Nome:</strong> {info['nome']}</p>
            <p><strong>Objetivo:</strong> {info['objetivo']}</p>
        </div>
        """, unsafe_allow_html=True)
        
        # Métricas de saúde
        if info['peso'] and info['altura']:
            calc = HealthCalculator()
            imc = calc.calculate_imc(info['peso'], info['altura'])
            imc_cat, imc_desc = calc.classify_imc(imc)
            
            st.markdown(f"""
            <div class="sidebar-card">
                <h3>📊 Métricas de Saúde</h3>
                <div class="metric-row">
                    <span class="metric-label">IMC</span>
                    <span class="metric-value">{imc:.1f}</span>
                </div>
                <div class="metric-row">
                    <span class="metric-label">Classificação</span>
                    <span class="metric-value">{imc_desc}</span>
                </div>
                <div class="metric-row">
                    <span class="metric-label">Peso</span>
                    <span class="metric-value">{info['peso']} kg</span>
                </div>
                <div class="metric-row">
                    <span class="metric-label">Altura</span>
                    <span class="metric-value">{info['altura']} cm</span>
                </div>
            </div>
            """, unsafe_allow_html=True)
        
        # Base científica
        if st.session_state.documents_loaded:
            from document_curator import get_document_curator
            curator = get_document_curator()
            approved_docs = curator.get_approved_files()
            
            st.markdown(f"""
            <div class="sidebar-card">
                <h3>📚 Base Científica</h3>
                <p>✅ <strong>{len(approved_docs)}</strong> documentos curados</p>
            </div>
            """, unsafe_allow_html=True)
            
            with st.expander("📖 Ver documentos", expanded=False):
                for doc_name in approved_docs[:5]:
                    metadata = curator.get_metadata(doc_name)
                    if metadata:
                        st.markdown(f"**• {metadata['title']}**")
                        st.caption(f"Evidência: Nível {metadata['evidence_level']}")
        
        # Métricas de validação
        if st.session_state.show_validation_details:
            metrics = st.session_state.conversation_logger.get_metrics()
            
            if metrics:
                total = metrics.get('total_interactions', 0)
                avg_conf = metrics.get('avg_confidence', 0)
                
                st.markdown(f"""
                <div class="sidebar-card">
                    <h3>🔍 Métricas</h3>
                    <div class="metric-row">
                        <span class="metric-label">Interações</span>
                        <span class="metric-value">{total}</span>
                    </div>
                    <div class="metric-row">
                        <span class="metric-label">Confiança Média</span>
                        <span class="metric-value">{avg_conf:.0%}</span>
                    </div>
                </div>
                """, unsafe_allow_html=True)
        
        # Botões de ação
        if st.button("🔄 Editar Perfil", use_container_width=True):
            profile.reset_onboarding()
            st.rerun()
        
        if st.button("📊 Detalhes de Validação", use_container_width=True):
            st.session_state.show_validation_details = not st.session_state.show_validation_details
            st.rerun()

def render_onboarding():
    """Renderiza processo de onboarding"""
    render_hero_header()
    
    st.markdown("### 👋 Vamos começar!")
    st.markdown("Preciso conhecer você para personalizar as recomendações.")
    
    profile = st.session_state.user_profile
    step = st.session_state.onboarding_step
    total_steps = len(config.ONBOARDING_QUESTIONS)
    
    progress = step / total_steps
    st.progress(progress)
    st.caption(f"**Passo {step + 1} de {total_steps}**")
    
    if step < total_steps:
        question = config.ONBOARDING_QUESTIONS[step]
        
        st.markdown(f"#### {question['question']}")
        
        if question['type'] == 'text':
            answer = st.text_input("", placeholder="Digite aqui...", key=f"onboard_{step}")
        elif question['type'] == 'number':
            answer = st.number_input("", min_value=0, key=f"onboard_{step}")
        elif question['type'] == 'select':
            answer = st.selectbox("", question['options'], key=f"onboard_{step}")
        
        col1, col2, col3 = st.columns([1, 2, 1])
        with col2:
            if st.button("Próximo ➜", type="primary", use_container_width=True):
                if answer and question['validation'](answer):
                    profile.update_info(question['key'], answer)
                    st.session_state.onboarding_step += 1
                    st.rerun()
                else:
                    st.error("⚠️ Por favor, preencha corretamente")
    
    else:
        profile.complete_onboarding()
        st.success("✅ Perfil configurado com sucesso!")
        st.balloons()
        time.sleep(1)
        st.rerun()

def render_professional_sources(sources: List[Dict]):
    """Renderiza fontes científicas"""
    for source in sources:
        evidence_level = source.get('evidence_level', '?')
        title = source.get('title', source.get('filename', 'N/A'))
        page = source.get('page')
        relevance = source.get('relevance', 0)
        
        page_str = f" (p. {page})" if page else ""
        
        st.markdown(f"""
        <div class="source-card">
            <strong>[Doc {source['id']}]</strong> {title}{page_str}<br>
            <small>📊 Nível: {evidence_level} | 🎯 Relevância: {relevance:.0%}</small>
        </div>
        """, unsafe_allow_html=True)

def render_validation_badge(validation_data: Dict):
    """Renderiza badge de validação"""
    if not validation_data:
        return
    
    is_valid = validation_data.get('is_valid', False)
    score = validation_data.get('grounding_score', 0)
    coverage = validation_data.get('citation_coverage', 0)
    
    if is_valid:
        badge_class = "status-success"
        icon = "✅"
        text = "Validação Aprovada"
    else:
        badge_class = "status-warning"
        icon = "⚠️"
        text = "Com Ressalvas"
    
    st.markdown(f"""
    <div class="status-badge {badge_class}">
        {icon} <strong>{text}</strong> • Score: {score:.2f} • Cobertura: {coverage:.0%}
    </div>
    """, unsafe_allow_html=True)

def render_chat_interface():
    """Renderiza interface de chat"""
    render_hero_header()
    
    if not st.session_state.documents_loaded:
        st.warning("⚠️ Base científica não carregada")
        return
    
    load_rag_chain()
    
    # Mostrar histórico
    for message in st.session_state.chat_history:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
            
            if "fontes" in message and message["fontes"]:
                with st.expander("📚 Fontes Científicas", expanded=False):
                    render_professional_sources(message["fontes"])
            
            if "validation" in message and message["validation"]:
                render_validation_badge(message["validation"])
            
            if "tipo_busca" in message:
                tipo = message["tipo_busca"]
                
                if tipo == "grounded":
                    st.markdown('<div class="status-badge status-success">✅ Resposta Fundamentada</div>', unsafe_allow_html=True)
                elif tipo == "abstention":
                    st.markdown('<div class="status-badge status-warning">🚫 Abstenção</div>', unsafe_allow_html=True)
    
    # Input
    if user_input := st.chat_input("💬 Pergunte sobre nutrição e alimentação saudável..."):
        if st.session_state.processing:
            st.warning("⏳ Aguarde...")
            return
        
        st.session_state.processing = True
        st.session_state.user_profile.increment_interaction()
        
        st.session_state.chat_history.append({"role": "user", "content": user_input})
        
        with st.chat_message("user"):
            st.markdown(user_input)
        
        with st.chat_message("assistant"):
            status = st.empty()
            
            try:
                user_context = st.session_state.user_profile.get_summary()
                
                status.markdown("🔍 **Buscando evidências científicas...**")
                
                response_data = st.session_state.rag_chain.process_query_grounded(
                    user_input,
                    user_context=user_context
                )
                
                status.empty()
                
                full_response = response_data["resposta"]
                st.markdown(full_response)
                
                st.session_state.chat_history.append({
                    "role": "assistant",
                    "content": full_response,
                    "fontes": response_data.get("fontes", []),
                    "confidence": response_data.get("confianca", 0),
                    "tipo_busca": response_data.get("tipo_busca", "grounded"),
                    "validation": response_data.get("validation")
                })
                
                metadata = {
                    "fontes": response_data.get("fontes", []),
                    "confianca": response_data.get("confianca", 0),
                    "tipo_busca": response_data.get("tipo_busca", "grounded"),
                    "num_contextos": response_data.get("num_contextos", 0),
                    "evaluation": response_data.get("evaluation", {}),
                    "validation": response_data.get("validation"),
                    "grounding_score": response_data.get("grounding_score", 0)
                }
                
                st.session_state.conversation_logger.log_interaction(
                    user_query=user_input,
                    bot_response=full_response,
                    metadata=metadata
                )
                
                logger.info("✓ Interação registrada")
            
            except Exception as e:
                error_msg = f"❌ Erro: {str(e)}"
                st.error(error_msg)
                st.session_state.chat_history.append({"role": "assistant", "content": error_msg})
                logger.error(f"Erro: {e}")
            
            finally:
                st.session_state.processing = False
                st.rerun()

def main():
    """Função principal"""
    initialize_session_state()
    
    if not st.session_state.rag_initialized:
        with st.spinner("🚀 Inicializando sistema..."):
            initialize_rag_on_startup()
    
    if not st.session_state.user_profile.is_onboarding_complete():
        render_onboarding()
    else:
        render_dashboard()
        render_chat_interface()
    
    # Footer
    st.markdown("""
    <div style="text-align: center; margin-top: 3rem; padding: 1.5rem; color: var(--text-muted); font-size: 0.85rem; border-top: 1px solid var(--border);">
        💚 <strong style="color: var(--accent-color);">NutriAI v4.1</strong> • Powered by Gemini AI • Interface Premium Híbrida
    </div>
    """, unsafe_allow_html=True)

if __name__ == "__main__":
    main()
