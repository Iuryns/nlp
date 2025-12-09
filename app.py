# app.py
"""
NutriAI - Assistente Pessoal de Nutrição com RAG Otimizado
✨ Versão completa com logging, citações profissionais e performance otimizada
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
from rag_chain import IntelligentRAGChain, initialize_intelligent_rag_chain
from user_profile import UserProfile
from health_calculator import HealthCalculator
from logger_system import get_conversation_logger

# Configuração da página
st.set_page_config(
    page_title="NutriAI - Seu Coach Pessoal",
    page_icon="🥗",
    layout="wide",
    initial_sidebar_state="expanded"
)

# CSS Ultra Moderno e Otimizado
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
    
    * { 
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
        transition: all 0.2s ease;
    }
    
    .stApp {
        background: linear-gradient(-45deg, #0a0e27, #16213e, #1a1a2e, #0f3460);
        background-size: 400% 400%;
        animation: gradientShift 15s ease infinite;
    }
    
    @keyframes gradientShift {
        0%, 100% { background-position: 0% 50%; }
        50% { background-position: 100% 50%; }
    }
    
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, rgba(10, 14, 39, 0.95) 0%, rgba(22, 33, 62, 0.95) 100%);
        backdrop-filter: blur(20px);
        border-right: 1px solid rgba(255, 255, 255, 0.1);
    }
    
    .main-title {
        font-size: 2.5rem;
        font-weight: 700;
        text-align: center;
        background: linear-gradient(135deg, #00d4ff 0%, #0099ff 50%, #00ff88 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin: 1rem 0;
    }
    
    .subtitle {
        font-size: 1rem;
        text-align: center;
        color: #00d4ff;
        margin-bottom: 1.5rem;
        opacity: 0.9;
    }
    
    .metric-card {
        background: linear-gradient(135deg, rgba(0, 212, 255, 0.1) 0%, rgba(0, 153, 255, 0.1) 100%);
        border: 1px solid rgba(0, 212, 255, 0.3);
        border-radius: 15px;
        padding: 1rem;
        margin: 0.8rem 0;
        backdrop-filter: blur(10px);
    }
    
    .metric-card:hover {
        transform: translateY(-3px);
        box-shadow: 0 8px 25px rgba(0, 212, 255, 0.3);
    }
    
    .progress-bar {
        height: 25px;
        background: rgba(0, 212, 255, 0.2);
        border-radius: 15px;
        overflow: hidden;
        border: 1px solid rgba(0, 212, 255, 0.3);
    }
    
    .progress-fill {
        height: 100%;
        background: linear-gradient(90deg, #00d4ff, #00ff88);
        border-radius: 15px;
        transition: width 0.5s ease;
        display: flex;
        align-items: center;
        justify-content: center;
        color: white;
        font-weight: 600;
        font-size: 0.85rem;
    }
    
    .stChatMessage {
        background: rgba(22, 33, 62, 0.6) !important;
        border: 1px solid rgba(0, 212, 255, 0.2);
        border-radius: 15px;
        padding: 1rem;
        margin: 0.8rem 0;
        backdrop-filter: blur(10px);
    }
    
    .stButton > button {
        background: linear-gradient(135deg, #00d4ff 0%, #0099ff 100%);
        color: white;
        border: none;
        border-radius: 12px;
        padding: 0.6rem 1.5rem;
        font-weight: 600;
        transition: all 0.3s ease;
    }
    
    .stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 8px 25px rgba(0, 212, 255, 0.4);
    }
    
    .welcome-card {
        background: linear-gradient(135deg, rgba(0, 212, 255, 0.15) 0%, rgba(0, 153, 255, 0.15) 100%);
        border: 2px solid rgba(0, 212, 255, 0.4);
        border-radius: 20px;
        padding: 2rem;
        text-align: center;
        margin: 1.5rem 0;
    }
    
    .tip-card {
        background: linear-gradient(135deg, rgba(0, 255, 136, 0.1) 0%, rgba(0, 212, 255, 0.1) 100%);
        border-left: 4px solid #00ff88;
        border-radius: 10px;
        padding: 0.8rem;
        margin: 0.8rem 0;
        font-size: 0.9rem;
    }
    
    .source-card {
        background: linear-gradient(135deg, rgba(0, 212, 255, 0.1) 0%, rgba(0, 153, 255, 0.1) 100%);
        border-left: 4px solid #00d4ff;
        border-radius: 8px;
        padding: 0.8rem;
        margin: 0.5rem 0;
    }
    
    .source-badge {
        display: inline-block;
        background: rgba(0, 212, 255, 0.2);
        border: 1px solid #00d4ff;
        color: #00d4ff;
        padding: 0.2rem 0.6rem;
        border-radius: 12px;
        font-weight: 600;
        font-size: 0.85rem;
        margin-right: 0.5rem;
    }
    
    .relevance-high {
        color: #00ff88;
    }
    
    .relevance-medium {
        color: #ffd700;
    }
    
    .relevance-low {
        color: #ff6b6b;
    }
    
    .status-indicator {
        display: inline-flex;
        align-items: center;
        padding: 0.4rem 0.8rem;
        border-radius: 20px;
        font-size: 0.85rem;
        font-weight: 600;
        margin: 0.3rem;
    }
    
    .status-local {
        background: rgba(0, 255, 136, 0.2);
        border: 1px solid rgba(0, 255, 136, 0.4);
        color: #00ff88;
    }
    
    .status-enhanced {
        background: rgba(0, 212, 255, 0.2);
        border: 1px solid rgba(0, 212, 255, 0.4);
        color: #00d4ff;
    }
    
    .status-knowledge {
        background: rgba(255, 215, 0, 0.2);
        border: 1px solid rgba(255, 215, 0, 0.4);
        color: #ffd700;
    }
    
    /* Loading spinner customizado */
    .stSpinner > div {
        border-top-color: #00d4ff !important;
    }
    
    /* Otimização de input */
    .stChatInputContainer {
        border-top: 1px solid rgba(0, 212, 255, 0.2);
        padding: 1rem 0;
    }
    
    /* Scrollbar customizada */
    ::-webkit-scrollbar { width: 8px; }
    ::-webkit-scrollbar-track { background: rgba(22, 33, 62, 0.3); }
    ::-webkit-scrollbar-thumb { 
        background: linear-gradient(180deg, #00d4ff, #0099ff);
        border-radius: 10px;
    }
    
    /* Expander customizado */
    .streamlit-expanderHeader {
        background: rgba(0, 212, 255, 0.1);
        border-radius: 10px;
    }
</style>
""", unsafe_allow_html=True)

# Configurar logging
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
    if "show_metrics_panel" not in st.session_state:
        st.session_state.show_metrics_panel = False
    if "processing" not in st.session_state:
        st.session_state.processing = False


@lru_cache(maxsize=128)
def cached_rag_init():
    """Cache da inicialização do RAG para performance"""
    return initialize_intelligent_rag_chain()


def initialize_rag_on_startup():
    """Inicializa o RAG automaticamente na primeira execução"""
    if st.session_state.rag_initialized:
        return True
    
    try:
        vectorstore_path = Path(config.VECTORSTORE_PATH)
        if vectorstore_path.exists():
            logger.info("✓ Vector store já existe")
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
        
        progress_text.text("🔄 Carregando documentos...")
        progress_bar.progress(20)
        
        st.session_state.doc_manager = initialize_document_manager()
        documents = st.session_state.doc_manager.load_documents_from_directory(str(doc_path))
        
        progress_text.text("⚙️ Processando documentos...")
        progress_bar.progress(50)
        
        if documents:
            processed_docs = st.session_state.doc_manager.process_documents(documents)
            
            progress_text.text("💾 Indexando no vector store...")
            progress_bar.progress(80)
            
            st.session_state.doc_manager.create_vectorstore(processed_docs)
            st.session_state.documents_loaded = True
            st.session_state.rag_initialized = True
            
            progress_bar.progress(100)
            progress_text.text("✅ Base de conhecimento pronta!")
            time.sleep(1)
            progress_text.empty()
            progress_bar.empty()
            
            logger.info(f"✓ {len(documents)} documentos indexados")
            return True
        
        return False
        
    except Exception as e:
        logger.error(f"Erro ao inicializar RAG: {e}")
        st.error(f"❌ Erro: {str(e)}")
        return False


def load_rag_chain():
    """Carrega a cadeia RAG inteligente com cache"""
    if st.session_state.rag_chain is None:
        try:
            st.session_state.rag_chain = cached_rag_init()
        except Exception as e:
            logger.error(f"Erro ao inicializar RAGChain: {e}")
            st.error(f"❌ Erro ao inicializar RAG: {str(e)}")


def render_onboarding():
    """Renderiza o processo de onboarding"""
    st.markdown('<h1 class="main-title">👋 Bem-vindo ao NutriAI!</h1>', unsafe_allow_html=True)
    st.markdown('<p class="subtitle">Seu assistente pessoal de nutrição inteligente</p>', unsafe_allow_html=True)
    
    st.markdown("""
    <div class="welcome-card">
        <h2 style="color: #00d4ff; margin: 0;">🌟 Vamos começar sua jornada!</h2>
        <p style="color: rgba(255, 255, 255, 0.8); margin: 0.5rem 0;">
            Preciso conhecer você melhor para personalizar minhas recomendações!
        </p>
    </div>
    """, unsafe_allow_html=True)
    
    current_step = st.session_state.onboarding_step
    questions = config.ONBOARDING_QUESTIONS
    
    if current_step < len(questions):
        question_data = questions[current_step]
        
        # Barra de progresso
        progress = (current_step / len(questions)) * 100
        st.markdown(f"""
        <div style="margin: 1.5rem 0;">
            <div style="color: #00d4ff; margin-bottom: 0.5rem; font-size: 0.9rem;">
                Progresso: {current_step}/{len(questions)} ✨
            </div>
            <div class="progress-bar">
                <div class="progress-fill" style="width: {progress}%;">{int(progress)}%</div>
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        # Pergunta atual
        st.markdown(f"### {question_data['question']}")
        
        answer = None
        
        if question_data['type'] == 'text':
            answer = st.text_input("Sua resposta:", key=f"q_{current_step}", label_visibility="collapsed")
        
        elif question_data['type'] == 'number':
            answer = st.number_input(
                "Sua resposta:",
                min_value=0.0,
                max_value=500.0,
                step=0.1 if question_data['key'] == 'peso' else 1.0,
                key=f"q_{current_step}",
                label_visibility="collapsed"
            )
        
        elif question_data['type'] == 'select':
            answer = st.selectbox(
                "Escolha uma opção:",
                options=["Selecione..."] + question_data['options'],
                key=f"q_{current_step}",
                label_visibility="collapsed"
            )
            if answer == "Selecione...":
                answer = None
        
        col1, col2, col3 = st.columns([1, 2, 1])
        
        with col2:
            if st.button("➡️ Próximo", use_container_width=True, type="primary"):
                if answer and question_data['validation'](answer):
                    st.session_state.user_profile.update_basic_info(**{question_data['key']: answer})
                    st.session_state.onboarding_step += 1
                    st.rerun()
                else:
                    st.error("⚠️ Por favor, forneça uma resposta válida.")
    
    else:
        st.markdown("""
        <div class="welcome-card">
            <h2 style="color: #00ff88; margin: 0;">🎉 Perfeito! Calculando suas métricas...</h2>
        </div>
        """, unsafe_allow_html=True)
        
        with st.spinner("Calculando..."):
            time.sleep(0.5)
            calculate_and_save_metrics()
        
        st.session_state.user_profile.complete_onboarding()
        st.success("✅ Perfil criado com sucesso!")
        time.sleep(1)
        st.rerun()


def calculate_and_save_metrics():
    """Calcula e salva todas as métricas de saúde do usuário"""
    profile = st.session_state.user_profile
    info = profile.data["basic_info"]
    calc = HealthCalculator()
    
    # IMC
    imc, classificacao_imc, msg_imc = calc.calcular_imc(info['peso'], info['altura'])
    
    # Água diária
    nivel_map = {
        "Sedentário (pouco ou nenhum exercício)": "sedentario",
        "Leve (exercício 1-3 dias/semana)": "leve",
        "Moderado (exercício 3-5 dias/semana)": "moderado",
        "Intenso (exercício 6-7 dias/semana)": "intenso"
    }
    nivel_atividade = nivel_map.get(info.get('nivel_atividade', ''), 'moderado')
    agua_ml, msg_agua = calc.calcular_agua_diaria(info['peso'], nivel_atividade)
    
    # TMB
    tmb, msg_tmb = calc.calcular_tmb(info['peso'], info['altura'], info['idade'], info['genero'])
    
    # Calorias
    calorias, msg_calorias = calc.calcular_calorias_objetivo(tmb, nivel_atividade, info['objetivo'])
    
    # Salvar
    profile.update_health_metrics(
        imc=imc,
        classificacao_imc=classificacao_imc,
        agua_diaria=agua_ml,
        tmb=tmb,
        calorias_objetivo=calorias
    )
    
    # Mensagem motivacional
    st.session_state.chat_history.append({
        "role": "assistant",
        "content": f"""🎉 **Suas Métricas Foram Calculadas!**

{msg_imc}

📊 **Resumo do Seu Perfil:**
- **IMC**: {imc} ({classificacao_imc})
- **Água Diária**: {agua_ml}ml ({agua_ml/1000:.1f}L)
- **TMB**: {tmb} kcal/dia
- **Meta Calórica**: {calorias} kcal/dia

{calc.get_dica_motivacional(info['objetivo'])}

Estou aqui para te ajudar! 💪✨
"""
    })


def render_dashboard():
    """Renderiza dashboard personalizado na sidebar"""
    profile = st.session_state.user_profile
    info = profile.data["basic_info"]
    metrics = profile.data["health_metrics"]
    
    with st.sidebar:
        st.markdown(f"""
        <div style="text-align: center; padding: 0.8rem 0;">
            <h2 style="color: #00d4ff; margin: 0; font-size: 1.5rem;">👋 {info['nome']}!</h2>
            <p style="color: rgba(255, 255, 255, 0.6); margin: 0.3rem 0; font-size: 0.85rem;">
                {info['objetivo']}
            </p>
        </div>
        """, unsafe_allow_html=True)
        
        st.divider()
        
        # Métricas principais
        st.markdown("### 📊 Suas Métricas")
        
        col1, col2 = st.columns(2)
        with col1:
            st.metric("IMC", f"{metrics['imc']}", delta=metrics['classificacao_imc'], delta_color="off")
        with col2:
            st.metric("TMB", f"{metrics['tmb']}", delta="kcal/dia", delta_color="off")
        
        # Progresso de água
        st.markdown("### 💧 Hidratação")
        water_progress = profile.get_water_progress()
        progress_pct = water_progress['progresso_pct']
        
        st.markdown(f"""
        <div class="progress-bar">
            <div class="progress-fill" style="width: {progress_pct}%;">{int(progress_pct)}%</div>
        </div>
        <p style="color: rgba(255, 255, 255, 0.7); margin: 0.5rem 0; text-align: center; font-size: 0.85rem;">
            {water_progress['consumido_ml']}ml / {water_progress['objetivo_ml']}ml
        </p>
        """, unsafe_allow_html=True)
        
        # Botões de água compactos
        col1, col2, col3 = st.columns(3)
        with col1:
            if st.button("200", use_container_width=True, key="water_200"):
                profile.log_water_intake(200)
                st.rerun()
        with col2:
            if st.button("300", use_container_width=True, key="water_300"):
                profile.log_water_intake(300)
                st.rerun()
        with col3:
            if st.button("500", use_container_width=True, key="water_500"):
                profile.log_water_intake(500)
                st.rerun()
        
        st.divider()
        
        # Dica diária
        st.markdown("### 💡 Dica do Dia")
        dica = HealthCalculator.get_dica_motivacional(info['objetivo'])
        st.markdown(f'<div class="tip-card">{dica}</div>', unsafe_allow_html=True)
        
        st.divider()
        
        # Controles
        if st.button("📊 Ver Métricas", use_container_width=True, key="show_metrics"):
            st.session_state.show_metrics_panel = not st.session_state.show_metrics_panel
        
        if st.button("🗑️ Limpar Chat", use_container_width=True, key="clear_chat"):
            st.session_state.chat_history = []
            st.success("✅ Chat limpo!")
            time.sleep(0.3)
            st.rerun()


def render_metrics_panel():
    """Renderiza painel de métricas de logging"""
    if not st.session_state.show_metrics_panel:
        return
    
    logger_obj = st.session_state.conversation_logger
    metrics = logger_obj.get_metrics()
    
    if not metrics:
        st.info("📊 Nenhuma métrica disponível ainda. Converse um pouco!")
        return
    
    st.markdown("### 📊 Métricas de Conversação")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Total", metrics.get('total_interactions', 0))
    with col2:
        st.metric("Avg Confiança", f"{metrics.get('avg_confidence', 0):.0%}")
    with col3:
        st.metric("Com Fontes", metrics.get('sources_used', 0))
    with col4:
        st.metric("Erros", metrics.get('errors_count', 0))
    
    # Distribuição de tipos de busca
    search_types = metrics.get('search_types', {})
    if search_types:
        st.markdown("**Tipos de Busca:**")
        for search_type, count in search_types.items():
            st.markdown(f"- {search_type}: {count}")


def render_professional_sources(sources_list: List[Dict]):
    """Renderiza fontes de forma profissional com todas as informações"""
    if not sources_list:
        return
    
    for source in sources_list:
        # Extrair informações
        doc_id = source.get('id', '?')
        filename = source.get('filename', 'Desconhecido')
        page = source.get('page')
        relevance = source.get('relevance', 0)
        
        # Badge de relevância
        if relevance > 0.7:
            relevance_badge = "🟢 Alta"
            relevance_class = "relevance-high"
        elif relevance > 0.5:
            relevance_badge = "🟡 Média"
            relevance_class = "relevance-medium"
        else:
            relevance_badge = "🔴 Baixa"
            relevance_class = "relevance-low"
        
        # Formatar página
        page_info = f" • Página **{page}**" if page is not None else ""
        
        # Renderizar
        st.markdown(f"""
        <div class="source-card">
            <div style="display: flex; align-items: center; gap: 0.5rem; flex-wrap: wrap;">
                <span class="source-badge">Doc {doc_id}</span>
                <span style="color: white; font-weight: 500;">{filename}</span>
            </div>
            <div style="margin-top: 0.4rem; font-size: 0.85rem; color: rgba(255, 255, 255, 0.7);">
                {page_info}
                <span style="margin-left: 0.5rem;">•</span>
                <span class="{relevance_class}" style="margin-left: 0.5rem;">{relevance_badge} ({relevance:.0%})</span>
            </div>
        </div>
        """, unsafe_allow_html=True)


def render_chat_interface():
    """Renderiza interface de chat otimizada"""
    st.markdown('<h1 class="main-title">🥗 NutriAI</h1>', unsafe_allow_html=True)
    st.markdown('<p class="subtitle">Seu Coach Pessoal de Nutrição</p>', unsafe_allow_html=True)
    
    if not st.session_state.documents_loaded:
        st.warning("⚠️ Base de conhecimento não carregada. Adicione documentos em 'documents/' e reinicie.")
        return
    
    load_rag_chain()
    
    # Painel de métricas (se ativo)
    render_metrics_panel()
    
    # Mostrar histórico
    for message in st.session_state.chat_history:
        with st.chat_message(message["role"], avatar="🧑‍💻" if message["role"] == "user" else "🤖"):
            st.write(message["content"])
            
            # Fontes profissionais
            if "fontes" in message and message["fontes"]:
                with st.expander("📚 Fontes Consultadas", expanded=False):
                    render_professional_sources(message["fontes"])
            
            # Status
            if "tipo_busca" in message:
                tipo = message["tipo_busca"]
                confidence = message.get("confidence", 0)
                
                if tipo == "local_enhanced":
                    status_class = "status-enhanced"
                    status_text = f"📄 Documentos Locais ({confidence:.0%})"
                elif tipo == "model_knowledge":
                    status_class = "status-knowledge"
                    status_text = f"🧠 Conhecimento do Modelo"
                else:
                    status_class = "status-local"
                    status_text = "📋 Local"
                
                st.markdown(f'<span class="{status_class} status-indicator">{status_text}</span>', unsafe_allow_html=True)
    
    # Input do usuário
    if user_input := st.chat_input("💬 Pergunte sobre nutrição, alimentação saudável..."):
        # Evitar processamento duplo
        if st.session_state.processing:
            st.warning("⏳ Aguarde a resposta anterior...")
            return
        
        st.session_state.processing = True
        st.session_state.user_profile.increment_interaction()
        
        # Adicionar pergunta do usuário
        st.session_state.chat_history.append({"role": "user", "content": user_input})
        
        with st.chat_message("user", avatar="🧑‍💻"):
            st.write(user_input)
        
        # Gerar resposta
        with st.chat_message("assistant", avatar="🤖"):
            # Placeholder para status
            status_placeholder = st.empty()
            
            try:
                # Contexto do usuário
                user_context = st.session_state.user_profile.get_summary()
                
                # Busca local
                status_placeholder.info("🔍 Buscando na base de conhecimento...")
                
                # Processar query
                response_data = st.session_state.rag_chain.process_query_intelligent(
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
                    "tipo_busca": response_data.get("tipo_busca", "local")
                })
                
                # 🔥 LOGGING: Registrar interação
                metadata = {
                    "fontes": response_data.get("fontes", []),
                    "confianca": response_data.get("confianca", 0),
                    "tipo_busca": response_data.get("tipo_busca", "local"),
                    "num_contextos": response_data.get("num_contextos", 0),
                    "evaluation": response_data.get("evaluation", {})
                }
                
                st.session_state.conversation_logger.log_interaction(
                    user_query=user_input,
                    bot_response=full_response,
                    metadata=metadata
                )
                
                logger.info(f"✓ Interação registrada no log")
                
            except Exception as e:
                error_msg = f"❌ Erro: {str(e)}"
                st.error(error_msg)
                st.session_state.chat_history.append({"role": "assistant", "content": error_msg})
                logger.error(f"Erro ao processar query: {e}")
            
            finally:
                st.session_state.processing = False
        
        st.rerun()


def main():
    """Função principal otimizada"""
    initialize_session_state()
    
    # Inicializar RAG automaticamente
    if not st.session_state.rag_initialized:
        with st.spinner("🚀 Inicializando sistema..."):
            initialize_rag_on_startup()
    
    # Verificar onboarding
    if not st.session_state.user_profile.is_onboarding_complete():
        render_onboarding()
    else:
        render_dashboard()
        render_chat_interface()
    
    # Footer compacto
    st.markdown("""
    <div style="text-align: center; padding: 1rem 0; margin-top: 2rem; border-top: 1px solid rgba(0, 212, 255, 0.2);">
        <p style="color: #00d4ff; font-size: 0.8rem; opacity: 0.7;">
            💚 NutriAI v2.0 • Gemini AI • Logging System Active • Professional Citations
        </p>
    </div>
    """, unsafe_allow_html=True)


if __name__ == "__main__":
    main()
