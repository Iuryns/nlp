# app.py
"""
NutriAI - Assistente de Educação Nutricional com RAG Grounded-Only
Versão TCC: 3.0 - Exclusivamente baseado em evidências científicas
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
    page_title="NutriAI - Educação Nutricional Baseada em Evidências",
    page_icon="🥗",
    layout="wide",
    initial_sidebar_state="expanded"
)

# CSS Otimizado
st.markdown("""
<style>
    /* Paleta de cores acadêmica */
    :root {
        --primary-color: #2E7D32;
        --secondary-color: #1B5E20;
        --accent-color: #66BB6A;
        --warning-color: #F57C00;
        --error-color: #D32F2F;
        --bg-light: #F1F8F4;
        --text-dark: #1B1B1B;
    }
    
    /* Header personalizado */
    .main-header {
        background: linear-gradient(135deg, var(--primary-color) 0%, var(--secondary-color) 100%);
        padding: 2rem;
        border-radius: 10px;
        color: white;
        margin-bottom: 2rem;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
    }
    
    .main-header h1 {
        margin: 0;
        font-size: 2rem;
        font-weight: 700;
    }
    
    .main-header p {
        margin: 0.5rem 0 0 0;
        opacity: 0.9;
        font-size: 0.95rem;
    }
    
    /* Badge de modo grounded */
    .grounded-badge {
        display: inline-block;
        background: #FFF;
        color: var(--primary-color);
        padding: 0.3rem 0.8rem;
        border-radius: 20px;
        font-size: 0.75rem;
        font-weight: 600;
        margin-top: 0.5rem;
    }
    
    /* Cards de métricas */
    .metric-card {
        background: white;
        padding: 1rem;
        border-radius: 8px;
        border-left: 4px solid var(--accent-color);
        margin-bottom: 1rem;
        box-shadow: 0 2px 4px rgba(0,0,0,0.05);
    }
    
    /* Status de validação */
    .validation-status {
        padding: 0.5rem 1rem;
        border-radius: 5px;
        font-size: 0.85rem;
        font-weight: 500;
        margin: 0.5rem 0;
    }
    
    .validation-valid {
        background: #E8F5E9;
        color: #2E7D32;
        border-left: 3px solid #66BB6A;
    }
    
    .validation-invalid {
        background: #FFF3E0;
        color: #E65100;
        border-left: 3px solid #FB8C00;
    }
    
    .validation-abstain {
        background: #F3E5F5;
        color: #7B1FA2;
        border-left: 3px solid #AB47BC;
    }
    
    /* Citações científicas */
    .scientific-citation {
        background: #F5F5F5;
        border-left: 3px solid var(--primary-color);
        padding: 0.8rem;
        margin: 0.5rem 0;
        font-size: 0.9rem;
        border-radius: 4px;
    }
    
    /* Alertas */
    .alert-grounded {
        background: #E3F2FD;
        border: 1px solid #2196F3;
        color: #0D47A1;
        padding: 1rem;
        border-radius: 6px;
        margin: 1rem 0;
    }
    
    /* Chat messages */
    .stChatMessage {
        background: white !important;
        border-radius: 10px !important;
        padding: 1rem !important;
        margin-bottom: 1rem !important;
        box-shadow: 0 2px 4px rgba(0,0,0,0.05) !important;
    }
    
    /* Fontes consultadas */
    .sources-section {
        background: #FAFAFA;
        border: 1px solid #E0E0E0;
        border-radius: 6px;
        padding: 1rem;
        margin-top: 1rem;
    }
    
    .source-item {
        padding: 0.5rem;
        border-bottom: 1px solid #EEEEEE;
        font-size: 0.9rem;
    }
    
    .source-item:last-child {
        border-bottom: none;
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
    """Cache da inicialização do RAG"""
    return initialize_grounded_rag_chain()

def initialize_rag_on_startup():
    """Inicializa o RAG automaticamente (modo grounded)"""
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
        
        # Mostrar progresso
        progress_text = st.empty()
        progress_bar = st.progress(0)
        
        progress_text.text("🔄 Carregando documentos curados...")
        progress_bar.progress(20)
        
        st.session_state.doc_manager = initialize_document_manager()
        documents = st.session_state.doc_manager.load_documents_from_directory(
            str(doc_path), 
            validate_curation=True  # 🆕 Validação obrigatória
        )
        
        progress_text.text("⚙️ Processando documentos científicos...")
        progress_bar.progress(50)
        
        if documents:
            processed_docs = st.session_state.doc_manager.process_documents(documents)
            
            progress_text.text("💾 Indexando no vector store...")
            progress_bar.progress(80)
            
            st.session_state.doc_manager.create_vectorstore(processed_docs)
            st.session_state.documents_loaded = True
            st.session_state.rag_initialized = True
            
            progress_bar.progress(100)
            progress_text.text("✅ Base científica pronta!")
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

def render_grounded_mode_info():
    """🆕 Renderiza informações sobre o modo grounded"""
    if not st.session_state.grounded_mode_info_shown:
        st.markdown("""
        <div class="alert-grounded">
            <h4>🎓 Modo Grounded-Only Ativado</h4>
            <p><strong>Este sistema opera exclusivamente com base em evidências científicas:</strong></p>
            <ul>
                <li>✅ Todas as respostas são fundamentadas em documentos curados</li>
                <li>✅ Citações científicas obrigatórias em cada resposta</li>
                <li>✅ Abstenção automática quando não há evidência suficiente</li>
                <li>✅ Validação de citações ativada</li>
            </ul>
            <p><em>Conforme boas práticas de IA responsável e LGPD Art. 20</em></p>
        </div>
        """, unsafe_allow_html=True)
        
        if st.button("Entendi ✓"):
            st.session_state.grounded_mode_info_shown = True
            st.rerun()

def render_onboarding():
    """Renderiza processo de onboarding"""
    st.markdown('''
    <div class="main-header">
        <h1>🥗 NutriAI</h1>
        <p>Seu assistente de educação nutricional baseado em evidências científicas</p>
        <span class="grounded-badge">🔬 GROUNDED-ONLY MODE</span>
    </div>
    ''', unsafe_allow_html=True)
    
    st.markdown("""
    ### 👋 Bem-vindo(a) ao NutriAI!
    
    Preciso conhecer você melhor para personalizar as informações científicas.
    """)
    
    profile = st.session_state.user_profile
    step = st.session_state.onboarding_step
    total_steps = len(config.ONBOARDING_QUESTIONS)
    
    # Progresso
    progress = step / total_steps
    st.progress(progress)
    st.caption(f"Passo {step + 1} de {total_steps}")
    
    if step < total_steps:
        question = config.ONBOARDING_QUESTIONS[step]
        
        st.markdown(f"### {question['question']}")
        
        if question['type'] == 'text':
            answer = st.text_input("Sua resposta:", key=f"onboard_{step}")
        elif question['type'] == 'number':
            answer = st.number_input("Sua resposta:", min_value=0, key=f"onboard_{step}")
        elif question['type'] == 'select':
            answer = st.selectbox("Escolha uma opção:", question['options'], key=f"onboard_{step}")
        
        col1, col2 = st.columns([1, 4])
        with col1:
            if st.button("Próximo ➡️", type="primary", use_container_width=True):
                if answer and question['validation'](answer):
                    profile.update_info(question['key'], answer)
                    st.session_state.onboarding_step += 1
                    st.rerun()
                else:
                    st.error("⚠️ Resposta inválida. Tente novamente.")
    
    else:
        profile.complete_onboarding()
        st.success("✅ Perfil completo!")
        st.balloons()
        time.sleep(1)
        st.rerun()

def render_dashboard():
    """Renderiza dashboard lateral"""
    with st.sidebar:
        st.markdown('''
        <div class="main-header" style="padding: 1rem;">
            <h1 style="font-size: 1.5rem;">📊 Dashboard</h1>
            <span class="grounded-badge">🔬 MODO CIENTÍFICO</span>
        </div>
        ''', unsafe_allow_html=True)
        
        profile = st.session_state.user_profile
        info = profile.get_info()
        
        # Informações do usuário
        st.markdown("### 👤 Seu Perfil")
        st.markdown(f"**Nome:** {info['nome']}")
        st.markdown(f"**Objetivo:** {info['objetivo']}")
        
        # Métricas de saúde
        if info['peso'] and info['altura']:
            calc = HealthCalculator()
            imc = calc.calculate_imc(info['peso'], info['altura'])
            st.markdown(f"**IMC:** {imc:.1f}")
        
        st.divider()
        
        # 🆕 Status do corpus científico
        st.markdown("### 📚 Base Científica")
        
        if st.session_state.documents_loaded:
            from document_curator import get_document_curator
            curator = get_document_curator()
            approved_docs = curator.get_approved_files()
            
            st.markdown(f"✅ **{len(approved_docs)} documentos curados**")
            
            with st.expander("Ver documentos"):
                for doc_name in approved_docs[:5]:
                    metadata = curator.get_metadata(doc_name)
                    if metadata:
                        st.markdown(f"**• {metadata['title']}**")
                        st.caption(f"Evidência: Nível {metadata['evidence_level']}")
        else:
            st.warning("⚠️ Base científica não carregada")
        
        st.divider()
        
        # 🆕 Métricas de validação
        if st.session_state.show_validation_details:
            st.markdown("### 🔍 Validação")
            metrics = get_conversation_logger().get_metrics()
            
            if metrics:
                total = metrics.get('total_interactions', 0)
                st.metric("Total de Interações", total)
                
                avg_conf = metrics.get('avg_confidence', 0)
                st.metric("Confiança Média", f"{avg_conf:.0%}")
        
        st.divider()
        
        # Botões de ação
        if st.button("🔄 Editar Perfil", use_container_width=True):
            profile.reset_onboarding()
            st.rerun()
        
        if st.button("📊 Detalhes de Validação", use_container_width=True):
            st.session_state.show_validation_details = not st.session_state.show_validation_details
            st.rerun()

def render_professional_sources(sources: List[Dict]):
    """🆕 Renderiza fontes científicas profissionalmente"""
    st.markdown('<div class="sources-section">', unsafe_allow_html=True)
    st.markdown("#### 📚 Fontes Científicas")
    
    for source in sources:
        evidence_level = source.get('evidence_level', '?')
        title = source.get('title', source.get('filename', 'N/A'))
        page = source.get('page')
        relevance = source.get('relevance', 0)
        
        page_str = f" (p. {page})" if page else ""
        
        st.markdown(f"""
        <div class="source-item">
            <strong>[Doc {source['id']}]</strong> {title}{page_str}<br>
            <small>Nível de Evidência: {evidence_level} | Relevância: {relevance:.0%}</small>
        </div>
        """, unsafe_allow_html=True)
    
    st.markdown('</div>', unsafe_allow_html=True)

def render_validation_badge(validation_data: Dict):
    """🆕 Renderiza badge de validação de citações"""
    if not validation_data:
        return
    
    is_valid = validation_data.get('is_valid', False)
    score = validation_data.get('grounding_score', 0)
    coverage = validation_data.get('citation_coverage', 0)
    
    if is_valid:
        css_class = "validation-valid"
        icon = "✅"
        text = "Validação Aprovada"
    else:
        css_class = "validation-invalid"
        icon = "⚠️"
        text = "Validação com Ressalvas"
    
    st.markdown(f"""
    <div class="validation-status {css_class}">
        {icon} <strong>{text}</strong><br>
        <small>Score de Grounding: {score:.2f} | Cobertura de Citações: {coverage:.0%}</small>
    </div>
    """, unsafe_allow_html=True)

def render_chat_interface():
    """Renderiza interface de chat grounded"""
    st.markdown('''
    <div class="main-header">
        <h1>🥗 NutriAI - Chat Científico</h1>
        <p>Pergunte sobre nutrição e receba respostas baseadas em evidências</p>
        <span class="grounded-badge">🔬 100% FUNDAMENTADO EM CORPUS CIENTÍFICO</span>
    </div>
    ''', unsafe_allow_html=True)
    
    # 🆕 Informação sobre modo grounded
    render_grounded_mode_info()
    
    if not st.session_state.documents_loaded:
        st.warning("⚠️ Base científica não carregada. Adicione documentos curados e reinicie.")
        return
    
    load_rag_chain()
    
    # Mostrar histórico
    for message in st.session_state.chat_history:
        with st.chat_message(message["role"], avatar="🧑💻" if message["role"] == "user" else "🤖"):
            st.write(message["content"])
            
            # 🆕 Fontes científicas
            if "fontes" in message and message["fontes"]:
                with st.expander("📚 Fontes Científicas Consultadas", expanded=False):
                    render_professional_sources(message["fontes"])
            
            # 🆕 Badge de validação
            if "validation" in message and message["validation"]:
                render_validation_badge(message["validation"])
            
            # 🆕 Tipo de resposta
            if "tipo_busca" in message:
                tipo = message["tipo_busca"]
                
                if tipo == "grounded":
                    st.markdown(
                        '<div class="validation-status validation-valid">✅ Resposta Fundamentada</div>',
                        unsafe_allow_html=True
                    )
                elif tipo == "abstention":
                    st.markdown(
                        '<div class="validation-status validation-abstain">🚫 Abstenção Controlada</div>',
                        unsafe_allow_html=True
                    )
    
    # Input do usuário
    if user_input := st.chat_input("💬 Pergunte sobre nutrição baseada em evidências..."):
        if st.session_state.processing:
            st.warning("⏳ Aguarde a resposta anterior...")
            return
        
        st.session_state.processing = True
        st.session_state.user_profile.increment_interaction()
        
        # Adicionar pergunta
        st.session_state.chat_history.append({"role": "user", "content": user_input})
        
        with st.chat_message("user", avatar="🧑💻"):
            st.write(user_input)
        
        # Gerar resposta
        with st.chat_message("assistant", avatar="🤖"):
            status_placeholder = st.empty()
            
            try:
                user_context = st.session_state.user_profile.get_summary()
                
                status_placeholder.info("🔍 Buscando evidências científicas...")
                
                # 🆕 Processar no modo grounded
                response_data = st.session_state.rag_chain.process_query_grounded(
                    user_input,
                    user_context=user_context
                )
                
                status_placeholder.empty()
                
                # Mostrar resposta
                full_response = response_data["resposta"]
                st.write(full_response)
                
                # Adicionar ao histórico
                st.session_state.chat_history.append({
                    "role": "assistant",
                    "content": full_response,
                    "fontes": response_data.get("fontes", []),
                    "confidence": response_data.get("confianca", 0),
                    "tipo_busca": response_data.get("tipo_busca", "grounded"),
                    "validation": response_data.get("validation")
                })
                
                # 🆕 Logging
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
                
                logger.info(f"✓ Interação registrada (grounded mode)")
            
            except Exception as e:
                error_msg = f"❌ Erro: {str(e)}"
                st.error(error_msg)
                st.session_state.chat_history.append({"role": "assistant", "content": error_msg})
                logger.error(f"Erro ao processar query: {e}")
            
            finally:
                st.session_state.processing = False
                st.rerun()

def main():
    """Função principal"""
    initialize_session_state()
    
    # Inicializar RAG automaticamente
    if not st.session_state.rag_initialized:
        with st.spinner("🚀 Inicializando sistema grounded..."):
            initialize_rag_on_startup()
    
    # Verificar onboarding
    if not st.session_state.user_profile.is_onboarding_complete():
        render_onboarding()
    else:
        render_dashboard()
        render_chat_interface()
    
    # Footer
    st.markdown("""
    <div style="text-align: center; margin-top: 3rem; padding: 1rem; color: #666; font-size: 0.85rem;">
        💚 NutriAI v3.0-TCC • RAG Grounded-Only • Validação de Citações Ativa • Corpus Científico Curado
    </div>
    """, unsafe_allow_html=True)

if __name__ == "__main__":
    main()
