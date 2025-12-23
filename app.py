# app.py
"""
NutriAI - Interface Premium com Alto Contraste
Versão TCC: 5.1 - DESIGN CORRIGIDO E HARMONIOSO
"""

import os
import logging
import sys
import streamlit as st
import streamlit.components.v1 as components
from pathlib import Path
from typing import List, Dict, Set
import time
from datetime import datetime
from functools import lru_cache
import shutil
import json
import html
import textwrap
import mistune

# ============================================================================
# CONFIGURAÇÃO DE LOGGING
# ============================================================================

logging.basicConfig(
    level=logging.WARNING,
    format='%(levelname)s: %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)]
)

for lib in ['urllib3', 'google', 'sentence_transformers', 'transformers', 'torch', 'chromadb', 'httpx', 'httpcore']:
    logging.getLogger(lib).setLevel(logging.ERROR)

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

# ============================================================================
# IMPORTS DO SISTEMA
# ============================================================================

import config
from document_manager import DocumentManager, initialize_document_manager
from rag_chain import GroundedRAGChain, initialize_grounded_rag_chain
from user_profile import UserProfile
from health_calculator import HealthCalculator
from logger_system import get_conversation_logger

# Configuração da página
st.set_page_config(
    page_title="NutriAI - Assistente Nutricional Inteligente",
    page_icon="🥗",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ============================================================================
# DESIGN SYSTEM - CSS PROFISSIONAL COM ALTO CONTRASTE
# ============================================================================

def inject_premium_css():
    """Interface premium com animações e transições (mantém todas as funcionalidades)."""
    theme = st.session_state.get("ui_theme", "dark")
    st.markdown(
        f"<script>document.documentElement.setAttribute('data-theme','{theme}');</script>",
        unsafe_allow_html=True
    )

    st.markdown("""
    <style>
        /* =========================================================
           NUTRIAI UI 6.0 — "NASA-ish" (sem quebrar Streamlit)
           - Aurora background animada
           - Glass + neon borders
           - Transições suaves e micro-interações
           ========================================================= */

        /* ---------- THEME TOKENS ---------- */
        :root[data-theme="dark"]{
            --bg0:#070B14;
            --bg1:#0B1224;
            --bg2:#0F1A33;
            --card: rgba(255,255,255,.06);
            --card2: rgba(255,255,255,.08);
            --border: rgba(255,255,255,.12);
            --text: rgba(255,255,255,.92);
            --muted: rgba(255,255,255,.68);
            --muted2: rgba(255,255,255,.45);
            --accent:#5CF0B0;
            --accent2:#6AA8FF;
            --accent3:#C97BFF;
            --shadow: 0 24px 60px rgba(0,0,0,.45);
            --shadow2: 0 12px 30px rgba(0,0,0,.35);
            --radius: 18px;
            --radius2: 26px;
        }
        :root[data-theme="light"]{
            --bg0:#F7FAFF;
            --bg1:#EFF6FF;
            --bg2:#EAF2FF;
            --card: rgba(255,255,255,.82);
            --card2: rgba(255,255,255,.92);
            --border: rgba(10,18,36,.10);
            --text: rgba(10,18,36,.92);
            --muted: rgba(10,18,36,.65);
            --muted2: rgba(10,18,36,.45);
            --accent:#1FA971;
            --accent2:#2F76FF;
            --accent3:#8D45FF;
            --shadow: 0 24px 60px rgba(16,24,40,.12);
            --shadow2: 0 12px 30px rgba(16,24,40,.10);
            --radius: 18px;
            --radius2: 26px;
        }

        /* ---------- STREAMLIT HIDE ---------- */
        #MainMenu, footer, header { visibility: hidden; }

        /* ---------- APP BACKGROUND (AURORA) ---------- */
        .stApp{
            background:
                radial-gradient(1200px 800px at 10% 10%, rgba(92,240,176,.22), transparent 60%),
                radial-gradient(900px 700px at 90% 20%, rgba(106,168,255,.18), transparent 55%),
                radial-gradient(1100px 900px at 60% 110%, rgba(201,123,255,.14), transparent 55%),
                linear-gradient(135deg, var(--bg0), var(--bg1) 55%, var(--bg2));
            background-attachment: fixed;
        }

        /* Animated aurora layer */
        .stApp:before{
            content:"";
            position: fixed;
            inset:-30%;
            background:
                radial-gradient(40% 30% at 20% 30%, rgba(92,240,176,.22), transparent 60%),
                radial-gradient(35% 25% at 80% 35%, rgba(106,168,255,.18), transparent 60%),
                radial-gradient(30% 24% at 50% 75%, rgba(201,123,255,.16), transparent 60%);
            filter: blur(30px);
            opacity:.9;
            animation: auroraMove 14s ease-in-out infinite;
            pointer-events:none;
            z-index:0;
        }

        /* Subtle grain */
        .stApp:after{
            content:"";
            position: fixed;
            inset:0;
            background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='140' height='140'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='.8' numOctaves='2' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='140' height='140' filter='url(%23n)' opacity='.22'/%3E%3C/svg%3E");
            opacity:.05;
            mix-blend-mode: overlay;
            pointer-events:none;
            z-index:0;
        }

        @keyframes auroraMove{
            0%   { transform: translate3d(-2%, -1%, 0) rotate(0deg); }
            50%  { transform: translate3d(2%, 1%, 0) rotate(8deg); }
            100% { transform: translate3d(-2%, -1%, 0) rotate(0deg); }
        }

        /* ---------- LAYOUT ---------- */
        .block-container{
            max-width: 1400px !important;
            padding: 2.25rem 1.5rem 3rem !important;
            position: relative;
            z-index: 1;
            animation: pageIn .35s ease-out;
        }

        @keyframes pageIn{
            from{ opacity:0; transform: translateY(10px); }
            to{ opacity:1; transform: translateY(0); }
        }

        /* ---------- SIDEBAR ---------- */
        [data-testid="stSidebar"]{
            background: linear-gradient(180deg, var(--card2), var(--card));
            border-right: 1px solid var(--border);
            backdrop-filter: blur(16px);
            -webkit-backdrop-filter: blur(16px);
            box-shadow: var(--shadow2);
        }
        [data-testid="stSidebar"] > div:first-child{
            padding: 1.2rem 1.1rem 1.4rem;
        }

        /* ---------- TYPO ---------- */
        html, body, [class*="css"]{
            font-family: -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Inter,Arial,sans-serif;
            color: var(--text);
        }
        h1,h2,h3,h4{ letter-spacing: -0.02em; }

        /* ---------- HERO ---------- */
        .hero-header{
            position: relative;
            border-radius: var(--radius2);
            padding: 2.2rem 2rem;
            margin-bottom: 1.25rem;
            background: linear-gradient(180deg, var(--card2), var(--card));
            border: 1px solid var(--border);
            box-shadow: var(--shadow);
            overflow: hidden;
        }
        .hero-header:before{
            content:"";
            position:absolute;
            inset:-2px;
            background: linear-gradient(90deg, rgba(92,240,176,.0), rgba(92,240,176,.55), rgba(106,168,255,.55), rgba(201,123,255,.55), rgba(92,240,176,.0));
            filter: blur(14px);
            opacity:.7;
            animation: neonSweep 6s linear infinite;
        }
        @keyframes neonSweep{
            0%{ transform: translateX(-40%); }
            100%{ transform: translateX(40%); }
        }
        .hero-inner{ position:relative; z-index:1; display:flex; align-items:center; justify-content:space-between; gap: 1rem; flex-wrap:wrap; }
        .hero-title{
            display:flex; align-items:center; gap: .6rem;
            font-size: 2.2rem; font-weight: 900;
        }
        .hero-subtitle{ color: var(--muted); font-size: 1.05rem; font-weight: 550; margin-top: .25rem; }
        .status-pill{
            display:inline-flex; align-items:center; gap:.5rem;
            padding: .55rem .85rem;
            border-radius: 999px;
            border: 1px solid var(--border);
            background: rgba(0,0,0,.18);
            backdrop-filter: blur(10px);
            font-weight: 700;
            color: var(--text);
        }
        :root[data-theme="light"] .status-pill{ background: rgba(255,255,255,.65); }
        .dot{
            width:10px; height:10px; border-radius:999px;
            background: var(--accent);
            box-shadow: 0 0 16px rgba(92,240,176,.75);
            animation: pulse 1.6s ease-in-out infinite;
        }
        @keyframes pulse{
            0%,100%{ transform: scale(1); opacity: .9; }
            50%{ transform: scale(1.35); opacity: .55; }
        }

        /* ---------- PANELS / CARDS ---------- */
        .panel{
            background: linear-gradient(180deg, var(--card2), var(--card));
            border: 1px solid var(--border);
            border-radius: var(--radius2);
            box-shadow: var(--shadow2);
            padding: 1.25rem;
            overflow: hidden;
            position: relative;
        }
        .panel:after{
            content:"";
            position:absolute; inset:0;
            background: radial-gradient(600px 220px at 10% 0%, rgba(92,240,176,.10), transparent 55%);
            pointer-events:none;
            opacity:.9;
        }
        .panel > *{ position: relative; z-index: 1; }

        /* ---------- METRIC CARD ---------- */
        .metric-card{
            background: linear-gradient(180deg, var(--card2), var(--card));
            border: 1px solid var(--border);
            border-radius: var(--radius);
            padding: 1rem 1.05rem;
            box-shadow: var(--shadow2);
            transition: transform .18s ease, box-shadow .18s ease, border-color .18s ease;
            cursor: default;
        }
        .metric-card:hover{
            transform: translateY(-3px);
            border-color: rgba(92,240,176,.35);
            box-shadow: var(--shadow);
        }
        .metric-value{ font-size: 1.65rem; font-weight: 900; color: var(--text); }
        .metric-label{ margin-top:.15rem; font-size: .78rem; letter-spacing:.08em; text-transform:uppercase; color: var(--muted); font-weight: 800; }
        .metric-delta{ margin-top:.35rem; color: var(--muted2); font-weight: 650; font-size: .82rem; }

        /* ---------- CHAT ---------- */
        .chat-container{
            border-radius: var(--radius2);
            background: linear-gradient(180deg, var(--card2), var(--card));
            border: 1px solid var(--border);
            box-shadow: var(--shadow2);
            padding: 1rem;
            height: 62vh;
            overflow-y: auto;
            scroll-behavior: smooth;
        }

        /* Scrollbar */
        .chat-container::-webkit-scrollbar{ width: 10px; }
        .chat-container::-webkit-scrollbar-track{ background: transparent; }
        .chat-container::-webkit-scrollbar-thumb{
            background: rgba(255,255,255,.14);
            border-radius: 999px;
            border: 2px solid transparent;
            background-clip: padding-box;
        }
        :root[data-theme="light"] .chat-container::-webkit-scrollbar-thumb{ background: rgba(10,18,36,.16); }

        .chat-message{
            border-radius: 18px;
            padding: .95rem 1rem;
            margin: .6rem 0;
            box-shadow: 0 10px 24px rgba(0,0,0,.18);
            animation: msgIn .22s ease-out;
            border: 1px solid rgba(255,255,255,.10);
            backdrop-filter: blur(10px);
        }
        @keyframes msgIn{
            from{ opacity:0; transform: translateY(8px) scale(.99); }
            to{ opacity:1; transform: translateY(0) scale(1); }
        }
        .chat-message.user{
            background: linear-gradient(135deg, rgba(106,168,255,.38), rgba(201,123,255,.28));
            border-color: rgba(106,168,255,.35);
            margin-left: auto;
            max-width: 82%;
        }
        .chat-message.assistant{
            background: linear-gradient(135deg, rgba(92,240,176,.16), rgba(255,255,255,.06));
            border-color: rgba(92,240,176,.28);
            max-width: 86%;
        }
        :root[data-theme="light"] .chat-message.assistant{
            background: linear-gradient(135deg, rgba(31,169,113,.10), rgba(255,255,255,.85));
        }

        .chat-name{
            font-weight: 900;
            letter-spacing: -.01em;
            margin-bottom: .35rem;
        }
        .chat-content{
            line-height: 1.65;
            font-size: 1.0rem;
            color: var(--text);
            font-weight: 520;
        }
        .chat-meta{
            margin-top: .55rem;
            color: var(--muted2);
            font-size: .78rem;
            font-weight: 650;
        }

        .chat-avatar{
            width: 42px; height: 42px;
            border-radius: 999px;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            font-size: 1.25rem;
            border: 1px solid var(--border);
            background: rgba(0,0,0,.18);
            box-shadow: 0 10px 20px rgba(0,0,0,.20);
        }
        :root[data-theme="light"] .chat-avatar{ background: rgba(255,255,255,.7); }

        /* Typing dots */
        .typing{ display:flex; gap:8px; align-items:center; }
        .typing span{
            width: 8px; height: 8px;
            border-radius: 999px;
            background: var(--muted);
            animation: bounce 1.1s infinite ease-in-out;
        }
        .typing span:nth-child(2){ animation-delay: .15s; }
        .typing span:nth-child(3){ animation-delay: .30s; }
        @keyframes bounce{
            0%,100%{ transform: translateY(0); opacity:.55; }
            50%{ transform: translateY(-6px); opacity:.95; }
        }

        /* ---------- INPUTS / BUTTONS ---------- */
        .stTextInput input, .stNumberInput input, .stTextArea textarea, .stSelectbox [data-baseweb="select"]{
            border-radius: 14px !important;
            border: 1px solid var(--border) !important;
            background: rgba(255,255,255,.06) !important;
            color: var(--text) !important;
            backdrop-filter: blur(10px);
        }
        :root[data-theme="light"] .stTextInput input,
        :root[data-theme="light"] .stNumberInput input,
        :root[data-theme="light"] .stTextArea textarea,
        :root[data-theme="light"] .stSelectbox [data-baseweb="select"]{
            background: rgba(255,255,255,.85) !important;
            color: var(--text) !important;
        }

        .stTextInput input:focus, .stNumberInput input:focus, .stTextArea textarea:focus{
            outline: none !important;
            box-shadow: 0 0 0 4px rgba(92,240,176,.18) !important;
            border-color: rgba(92,240,176,.45) !important;
        }

        /* Buttons with "neon" hover */
        .stButton > button{
            border-radius: 14px !important;
            padding: .75rem 1rem !important;
            font-weight: 850 !important;
            border: 1px solid rgba(255,255,255,.14) !important;
            background: linear-gradient(135deg, rgba(92,240,176,.18), rgba(106,168,255,.16)) !important;
            color: var(--text) !important;
            box-shadow: var(--shadow2) !important;
            transition: transform .16s ease, box-shadow .16s ease, border-color .16s ease, filter .16s ease;
        }
        .stButton > button:hover{
            transform: translateY(-2px);
            border-color: rgba(92,240,176,.40) !important;
            box-shadow: var(--shadow) !important;
            filter: brightness(1.03);
        }
        .stButton > button:active{ transform: translateY(0px) scale(.99); }

        /* Primary buttons (Streamlit type="primary") */
        button[kind="primary"]{
            background: linear-gradient(135deg, rgba(92,240,176,.45), rgba(106,168,255,.35)) !important;
            border-color: rgba(92,240,176,.55) !important;
        }

        /* ---------- ALERTS ---------- */
        div[data-baseweb="notification"]{
            border-radius: 16px !important;
            border: 1px solid var(--border) !important;
            backdrop-filter: blur(10px);
        }

        /* ---------- TABS ---------- */
        .stTabs [data-baseweb="tab-list"]{
            gap: .35rem;
            padding: .35rem;
            border-radius: 16px;
            border: 1px solid var(--border);
            background: rgba(255,255,255,.06);
            backdrop-filter: blur(12px);
        }
        .stTabs [data-baseweb="tab"]{
            border-radius: 14px;
            font-weight: 900;
            color: var(--muted);
            padding: .6rem .9rem;
            transition: all .18s ease;
        }
        .stTabs [aria-selected="true"]{
            background: linear-gradient(135deg, rgba(92,240,176,.35), rgba(106,168,255,.25));
            color: var(--text);
            border: 1px solid rgba(92,240,176,.35);
        }


        /* Markdown inside chat bubbles */
        .chat-content p{ margin: 0 0 .65rem 0; }
        .chat-content p:last-child{ margin-bottom: 0; }
        .chat-content ul, .chat-content ol{
            margin: .35rem 0 .7rem 1.2rem;
            padding: 0;
        }
        .chat-content li{ margin: .18rem 0; }
        .chat-content code{
            padding: .15rem .35rem;
            border-radius: 8px;
            background: rgba(255,255,255,.10);
            border: 1px solid rgba(255,255,255,.12);
            font-size: .92em;
        }
        .chat-content pre code{
            display:block;
            padding: .75rem .85rem;
            overflow-x:auto;
        }

        /* ---------- RESPONSIVE ---------- */
        @media (max-width: 900px){
            .hero-title{ font-size: 1.6rem; }
            .chat-container{ height: 60vh; }
        }
    </style>
    """, unsafe_allow_html=True)


# ============================================================================
# FUNÇÕES AUXILIARES
# ============================================================================


# ============================================================================
# MARKDOWN -> HTML SEGURO (para preservar **negrito**, listas, etc.)
# ============================================================================

@lru_cache(maxsize=1)
def _md_renderer():
    """Renderizador Markdown->HTML com escape de HTML (evita injeção)."""
    return mistune.create_markdown(renderer=mistune.HTMLRenderer(escape=True))

def md_to_safe_html(text: str) -> str:
    try:
        return _md_renderer()(text or "")
    except Exception:
        # fallback ultra simples
        import html as _html
        return _html.escape(text or "").replace("\n", "<br>")



# ---------------------- Formatting helpers (Fontes / Validação) ----------------------

def _safe_str(x) -> str:
    try:
        return "" if x is None else str(x)
    except Exception:
        return ""

def _as_list(x):
    if x is None:
        return []
    if isinstance(x, list):
        return x
    if isinstance(x, tuple) or isinstance(x, set):
        return list(x)
    return [x]

def format_fontes(fontes) -> str:
    """Formata response['fontes'] em Markdown legível.
    Aceita lista de dicts (preferencial) ou strings.
    """
    fontes_list = _as_list(fontes)
    fontes_list = [f for f in fontes_list if f not in (None, "", [])]
    if not fontes_list:
        return ""

    lines = []
    for i, item in enumerate(fontes_list, start=1):
        if isinstance(item, dict):
            # Doc label
            doc = item.get("doc") or item.get("doc_id") or item.get("doc_index") or item.get("id") or item.get("ref") or f"Doc {i}"
            doc_label = f"[{doc}]" if isinstance(doc, str) and not doc.strip().startswith("[") else _safe_str(doc)

            title = item.get("titulo") or item.get("title") or item.get("document_title") or item.get("name") or ""
            author = item.get("autor") or item.get("author") or item.get("authors") or ""
            year = item.get("ano") or item.get("year") or item.get("date") or ""
            page = item.get("pagina") or item.get("page") or item.get("pages") or ""
            evidence = item.get("evidencia") or item.get("evidence") or item.get("evidence_level") or item.get("level") or ""

            file_ = item.get("arquivo") or item.get("file") or item.get("filename") or item.get("source") or item.get("path") or ""

            # Normaliza campos
            title = _safe_str(title).strip()
            author = _safe_str(author).strip()
            year = _safe_str(year).strip()
            file_ = _safe_str(file_).strip()
            page = _safe_str(page).strip()
            evidence = _safe_str(evidence).strip()

            parts = []
            if title:
                parts.append(title)
            if author or year:
                if author and year:
                    parts.append(f"{author} ({year})")
                elif author:
                    parts.append(author)
                else:
                    parts.append(f"({year})")
            if file_:
                parts.append(file_)
            if page:
                # aceita "5" ou "p.5"
                p = page if page.lower().startswith("p") else f"p.{page}"
                parts.append(p)
            if evidence:
                parts.append(f"evidência: {evidence}")

            if not parts:
                parts = ["Documento citado"]

            lines.append(f"- **{doc_label}** " + " | ".join(parts))
        else:
            # string / outro tipo
            text = _safe_str(item).strip()
            if text:
                lines.append(f"- {text}")

    return "\n".join(lines)

def _parse_valid_status(status):
    if isinstance(status, bool):
        return status
    if status is None:
        return None
    s = _safe_str(status).strip().lower()
    if s in {"valid", "valida", "válida", "ok", "true", "pass", "passed", "success", "sucesso"}:
        return True
    if s in {"invalid", "invalida", "inválida", "false", "fail", "failed", "error", "erro"}:
        return False
    return None

def _fmt_pct(x):
    if x is None:
        return ""
    try:
        v = float(x)
        if v <= 1.0:
            v *= 100.0
        # clamp simples
        if v < 0:
            v = 0.0
        if v > 100:
            v = 100.0
        return f"{v:.0f}%"
    except Exception:
        return _safe_str(x)

def _fmt_score(x):
    if x is None:
        return ""
    try:
        v = float(x)
        return f"{v:.2f}"
    except Exception:
        return _safe_str(x)

def format_validacao(validation) -> str:
    """Formata response['validation'] em Markdown legível."""
    if not validation or validation == {}:
        return ""

    if isinstance(validation, str):
        # já veio formatado
        return validation.strip()

    if not isinstance(validation, dict):
        return _safe_str(validation).strip()

    status_raw = (
        validation.get("status")
        if "status" in validation
        else validation.get("is_valid", validation.get("valid"))
    )
    is_valid = _parse_valid_status(status_raw)

    # métricas
    coverage = (
        validation.get("coverage")
        or validation.get("citation_coverage")
        or validation.get("coverage_pct")
        or validation.get("citation_coverage_pct")
    )
    grounding = (
        validation.get("grounding_score")
        or validation.get("grounding")
        or validation.get("score")
    )

    invalid = (
        validation.get("invalid_citations")
        or validation.get("invalid_docs")
        or validation.get("invalid")
        or []
    )
    invalid_list = [x for x in _as_list(invalid) if x not in (None, "", [])]

    # monta
    if is_valid is True:
        header = "✅ **VÁLIDA**"
    elif is_valid is False:
        header = "⚠️ **INVÁLIDA**"
    else:
        header = "ℹ️ **Não disponível**"

    bullets = []
    cov_txt = _fmt_pct(coverage)
    if cov_txt:
        bullets.append(f"- Cobertura de citações: **{cov_txt}**")
    gs_txt = _fmt_score(grounding)
    if gs_txt:
        bullets.append(f"- Grounding score: **{gs_txt}**")

    if invalid_list:
        # tenta manter formato [Doc X]
        inv_fmt = ", ".join(_safe_str(x) for x in invalid_list)
        bullets.append(f"- Citações inválidas: {inv_fmt}")
    elif is_valid is not None:
        bullets.append("- Citações inválidas: nenhuma")

    return "\n".join([header] + bullets).strip()

def build_assistant_message_from_rag_response(response: dict) -> str:
    """Combina resposta + fontes + validação em um único texto Markdown."""
    if not isinstance(response, dict):
        return _safe_str(response)

    resposta = (response.get("resposta") or response.get("answer") or response.get("response") or "").strip()

    fontes_md = format_fontes(response.get("fontes"))
    val_md = format_validacao(response.get("validation"))

    parts = []
    if resposta:
        parts.append(resposta)

    if fontes_md:
        parts.append("📚 **Fontes:**\n" + fontes_md)

    if val_md:
        parts.append("📋 **Validação:**\n" + val_md)

    # Se vier “abstention” (sem resposta), ainda pode mostrar validação/fontes se existirem
    if not parts:
        parts.append("Não encontrei evidências suficientes no corpus para responder com segurança.")

    return "\n\n".join(parts).strip()



def get_curated_filenames() -> Set[str]:
    """Obtém lista de arquivos já curados"""
    try:
        metadata_file = Path(config.DOCUMENTS_METADATA_FILE)
        if not metadata_file.exists():
            return set()
        
        with open(metadata_file, 'r', encoding='utf-8') as f:
            metadata = json.load(f)
        
        return set(metadata.keys())
    except Exception as e:
        logger.error(f"Erro ao ler metadados: {e}")
        return set()


# ============================================================================
# INICIALIZAÇÃO
# ============================================================================

def initialize_session_state():
    """Inicializa variáveis de sessão"""
    defaults = {
        "chat_history": [],
        "doc_manager": None,
        "rag_chain": None,
        "user_profile": UserProfile(),
        "conversation_logger": get_conversation_logger(),
        "documents_loaded": False,
        "rag_initialized": False,
        "onboarding_step": 0,
        "processing": False,
        "current_page": "chat",
        "auto_curation_done": False,
        "ui_theme": "dark"
    }
    
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value
    # Robustez: garante tipos corretos (evita perder histórico por estado corrompido)
    if not isinstance(st.session_state.get("chat_history"), list):
        st.session_state.chat_history = []



@lru_cache(maxsize=1)
def cached_rag_init():
    """Cache da inicialização do RAG"""
    return initialize_grounded_rag_chain()


def auto_curate_on_startup():
    """Curar automaticamente documentos pendentes"""
    if not config.ENABLE_ADVANCED_CURATION:
        return
    
    try:
        from advanced_curator import get_advanced_curator
        
        doc_path = Path(config.DOCUMENTS_PATH)
        pdf_files = list(doc_path.glob("*.pdf")) if doc_path.exists() else []
        
        if not pdf_files:
            return
        
        curated_files = get_curated_filenames()
        uncurated_files = [f for f in pdf_files if f.name not in curated_files]
        
        if uncurated_files:
            with st.spinner(f"🤖 Curando {len(uncurated_files)} documentos com IA..."):
                adv_curator = get_advanced_curator()
                
                progress_bar = st.progress(0)
                for i, pdf_path in enumerate(uncurated_files):
                    progress = (i + 1) / len(uncurated_files)
                    progress_bar.progress(progress)
                    adv_curator.curate_document_with_ai(str(pdf_path))
                
                progress_bar.empty()
                st.success(f"✅ {len(uncurated_files)} documentos curados!")
                time.sleep(1)
                st.session_state.rag_initialized = False
            
    except Exception as e:
        logger.error(f"Erro na curadoria automática: {e}")


def initialize_rag_on_startup():
    """Inicializa o RAG automaticamente"""
    if st.session_state.rag_initialized:
        return True
    
    try:
        vectorstore_path = Path(config.VECTORSTORE_PATH)
        
        if vectorstore_path.exists():
            st.session_state.documents_loaded = True
            st.session_state.rag_initialized = True
            return True
        
        doc_path = Path(config.DOCUMENTS_PATH)
        if not doc_path.exists() or not list(doc_path.glob("*.pdf")):
            return False
        
        with st.spinner("🔄 Inicializando sistema..."):
            progress_bar = st.progress(0)
            
            st.session_state.doc_manager = initialize_document_manager()
            progress_bar.progress(20)
            
            documents = st.session_state.doc_manager.load_documents_from_directory(
                str(doc_path), validate_curation=True
            )
            progress_bar.progress(50)
            
            if documents:
                processed_docs = st.session_state.doc_manager.process_documents(documents)
                progress_bar.progress(80)
                
                st.session_state.doc_manager.create_vectorstore(processed_docs)
                st.session_state.documents_loaded = True
                st.session_state.rag_initialized = True
                
                progress_bar.progress(100)
                progress_bar.empty()
                return True
        
        return False
        
    except Exception as e:
        logger.error(f"Erro ao inicializar RAG: {e}")
        st.error(f"❌ Erro: {str(e)}")
        return False


def run_full_setup():
    """Executa setup completo"""
    try:
        if st.session_state.doc_manager:
            st.session_state.doc_manager.vectorstore = None
        if st.session_state.rag_chain:
            st.session_state.rag_chain.doc_manager.vectorstore = None
        
        import gc
        gc.collect()
        time.sleep(1)
        
        with st.spinner("🚀 Executando setup completo..."):
            from advanced_curator import get_advanced_curator
            
            doc_path = Path(config.DOCUMENTS_PATH)
            pdf_files = list(doc_path.glob("*.pdf")) if doc_path.exists() else []
            
            if not pdf_files:
                st.error("❌ Nenhum PDF encontrado")
                return False
            
            # Curar
            adv_curator = get_advanced_curator()
            curated_files = get_curated_filenames()
            uncurated_files = [f for f in pdf_files if f.name not in curated_files]
            
            if uncurated_files:
                for pdf_path in uncurated_files:
                    adv_curator.curate_document_with_ai(str(pdf_path))
            
            # Limpar vectorstore
            vs_path = Path(config.VECTORSTORE_PATH)
            if vs_path.exists():
                shutil.rmtree(vs_path)
            
            # Reindexar
            st.session_state.rag_initialized = False
            st.session_state.documents_loaded = False
            st.session_state.doc_manager = None
            st.session_state.rag_chain = None
            
            doc_manager = initialize_document_manager()
            documents = doc_manager.load_documents_from_directory(
                str(doc_path), validate_curation=True
            )
            
            if documents:
                processed_docs = doc_manager.process_documents(documents)
                doc_manager.create_vectorstore(processed_docs)
                
                st.session_state.doc_manager = doc_manager
                st.session_state.documents_loaded = True
                st.session_state.rag_initialized = True
                
                st.balloons()
                st.success("🎉 Setup completo!")
                return True
        
        return False
        
    except Exception as e:
        logger.error(f"Erro no setup: {e}")
        st.error(f"❌ Erro: {str(e)}")
        return False


def load_rag_chain():
    """Carrega RAG chain"""
    if st.session_state.rag_chain is None:
        try:
            st.session_state.rag_chain = cached_rag_init()
        except Exception as e:
            logger.error(f"Erro ao inicializar RAG: {e}")


# ============================================================================
# COMPONENTES UI MODERNOS
# ============================================================================

def render_hero_header():
    """Hero header premium (status + micro-animações)."""
    status_ok = bool(st.session_state.get("rag_initialized"))
    status_label = "ONLINE" if status_ok else "INICIALIZANDO"
    status_desc = "RAG pronto" if status_ok else "Preparando base"

    html_block = f"""
<div class="hero-header">
  <div class="hero-inner">
    <div>
      <div class="hero-title">
        <span style="font-size:2.2rem;">🥗</span>
        <span>NutriAI</span>
      </div>
      <div class="hero-subtitle">Seu assistente nutricional baseado em evidências científicas</div>
    </div>
    <div class="status-pill" title="{status_desc}">
      <span class="dot" style="background:{'var(--accent)' if status_ok else 'rgba(255,255,255,.35)'}; box-shadow:{'0 0 16px rgba(92,240,176,.75)' if status_ok else 'none'};"></span>
      <span>{status_label}</span>
    </div>
  </div>
</div>
"""
    st.markdown(textwrap.dedent(html_block), unsafe_allow_html=True)


def render_chat_message(role: str, content: str):
    """Renderiza mensagem de chat preservando Markdown (**negrito**, listas etc.), com escape de HTML."""
    avatar = "👤" if role == "user" else "🤖"
    role_name = "Você" if role == "user" else "NutriAI"

    body_html = md_to_safe_html(content or "")
    ts = datetime.now().strftime("%H:%M")

    html_block = f"""
<div class="chat-message {role}">
  <div style="display:flex; gap:.85rem; align-items:flex-start;">
    <div class="chat-avatar">{avatar}</div>
    <div style="flex:1;">
      <div class="chat-name">{role_name}</div>
      <div class="chat-content">{body_html}</div>
      <div class="chat-meta">{ts}</div>
    </div>
  </div>
</div>
"""
    st.markdown(textwrap.dedent(html_block), unsafe_allow_html=True)


def render_metric_card(label: str, value: str, delta: str = ""):
    """Card de métrica com alto contraste"""
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-value">{value}</div>
        <div class="metric-label">{label}</div>
        {f'<div class="metric-delta">{delta}</div>' if delta else ''}
    </div>
    """, unsafe_allow_html=True)


# ============================================================================
# PÁGINAS
# ============================================================================

def render_onboarding():
    """Onboarding moderno"""
    profile = st.session_state.user_profile
    
    if profile.is_onboarding_complete():
        return False
    
    render_hero_header()
    
    st.markdown('<div class="panel">', unsafe_allow_html=True)
    
    st.markdown("## 👋 Bem-vindo ao NutriAI!")
    st.markdown("Vamos personalizar sua experiência com algumas informações.")
    
    current_step = st.session_state.onboarding_step
    
    if current_step >= len(config.ONBOARDING_QUESTIONS):
        profile.complete_onboarding()
        st.success("✅ Perfil configurado!")
        st.balloons()
        time.sleep(1)
        st.rerun()
        return False
    
    question = config.ONBOARDING_QUESTIONS[current_step]
    
    progress = (current_step + 1) / len(config.ONBOARDING_QUESTIONS)
    st.progress(progress)
    st.markdown(f"**Etapa {current_step + 1} de {len(config.ONBOARDING_QUESTIONS)}**")
    
    st.markdown(f"### {question['question']}")
    
    answer = None
    
    if question['type'] == 'text':
        answer = st.text_input("Sua resposta:", key=f"q_{current_step}")
    elif question['type'] == 'number':
        answer = st.number_input(
            "Sua resposta:",
            min_value=question.get('min_value', 0.0),
            max_value=question.get('max_value', 1000.0),
            step=question.get('step', 1.0),
            key=f"q_{current_step}"
        )
    elif question['type'] == 'select':
        answer = st.selectbox(
            "Selecione:",
            options=question['options'],
            key=f"q_{current_step}"
        )
    
    col1, col2, col3 = st.columns([1, 1, 1])
    
    with col1:
        if current_step > 0:
            if st.button("⬅️ Voltar"):
                st.session_state.onboarding_step -= 1
                st.rerun()
    
    with col3:
        if st.button("Próximo ➡️", type="primary"):
            try:
                if question['validation'](answer):
                    profile.update_info(question['key'], answer)
                    st.session_state.onboarding_step += 1
                    st.rerun()
                else:
                    st.error(question['error_message'])
            except Exception as e:
                st.error(f"❌ Erro: {str(e)}")
    
    st.markdown('</div>', unsafe_allow_html=True)
    return True


def render_dashboard():
    """Dashboard moderno"""
    profile = st.session_state.user_profile
    info = profile.get_info()
    
    if not all([info.get('peso'), info.get('altura'), info.get('idade')]):
        st.warning("⚠️ Complete seu perfil para ver métricas!")
        return
    
    st.markdown("## 📊 Dashboard Nutricional")
    
    calc = HealthCalculator()
    metrics = calc.get_health_metrics(
        peso=info['peso'],
        altura=info['altura'],
        idade=info['idade'],
        genero=info['genero'],
        nivel_atividade=info['nivel_atividade'],
        objetivo=info['objetivo']
    )
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        render_metric_card("IMC", f"{metrics['imc']['valor']:.1f}", metrics['imc']['descricao'])
    
    with col2:
        render_metric_card("TMB", f"{metrics['tmb']:.0f} kcal", "Taxa Metabólica Basal")
    
    with col3:
        render_metric_card("GET", f"{metrics['get']:.0f} kcal", "Gasto Energético Total")
    
    with col4:
        render_metric_card("Meta", f"{metrics['calorias']['target']:.0f} kcal", "Diária")
    
    st.markdown("---")
    
    st.markdown("### 🍽️ Macronutrientes")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        m = metrics['macros']['proteinas']
        render_metric_card("Proteínas", f"{m['gramas']:.0f}g", f"{m['percentual']:.0f}%")
    
    with col2:
        m = metrics['macros']['carboidratos']
        render_metric_card("Carboidratos", f"{m['gramas']:.0f}g", f"{m['percentual']:.0f}%")
    
    with col3:
        m = metrics['macros']['gorduras']
        render_metric_card("Gorduras", f"{m['gramas']:.0f}g", f"{m['percentual']:.0f}%")


def render_chat_interface():
    """Interface de chat premium (mantém lógica; melhora UX)."""
    st.markdown("## 💬 Converse com o NutriAI")

    if not st.session_state.rag_initialized:
        st.warning("⚠️ Sistema não está pronto. Aguarde...")
        if st.button("🔄 Tentar Inicializar"):
            initialize_rag_on_startup()
        return

    load_rag_chain()

    if st.session_state.rag_chain is None:
        st.error("❌ Erro ao carregar RAG")
        return

    st.markdown('<div class="panel">', unsafe_allow_html=True)

    # Container com scroll
    st.markdown('<div id="chat-scroll" class="chat-container">', unsafe_allow_html=True)

    for message in st.session_state.chat_history:
        render_chat_message(message["role"], message["content"])

    # Indicador de digitação quando estiver processando
    if st.session_state.processing:
        typing_block = """
<div class="chat-message assistant">
            <div style="display:flex; gap: .85rem; align-items:flex-start;">
                <div class="chat-avatar">🤖</div>
                <div style="flex:1;">
                    <div class="chat-name">NutriAI</div>
                    <div class="chat-content">
                        <div class="typing"><span></span><span></span><span></span></div>
                    </div>
                    <div class="chat-meta">processando…</div>
                </div>
            </div>
        </div>
        """
        st.markdown(textwrap.dedent(typing_block), unsafe_allow_html=True)

    st.markdown('</div>', unsafe_allow_html=True)  # chat-container

    # Auto-scroll para o fim (JS leve)
    components.html("""
        <script>
            const el = parent.document.querySelector('#chat-scroll');
            if (el) { el.scrollTop = el.scrollHeight; }
        </script>
    """, height=0)

    st.markdown('</div>', unsafe_allow_html=True)  # panel

    # Input
    user_query = st.chat_input("Digite sua pergunta sobre nutrição...")

    if user_query and not st.session_state.processing:
        st.session_state.chat_history.append({"role": "user", "content": user_query})
        st.session_state.processing = True
        st.rerun()

    # Processa a última pergunta (se estiver em modo processing e a última msg for user)
    if st.session_state.processing:
        # Garante que o processamento rode uma vez por pergunta
        if st.session_state.chat_history and st.session_state.chat_history[-1]["role"] == "user":
            with st.spinner("🤔 Pensando..."):
                try:
                    profile_summary = st.session_state.user_profile.get_summary()

                    response = st.session_state.rag_chain.process_query_grounded(
                        query=st.session_state.chat_history[-1]["content"],
                        user_context=profile_summary,
                        k=5,
                        score_threshold=0.5
                    )

                    
                    assistant_text = build_assistant_message_from_rag_response(response)

                    st.session_state.chat_history.append({
                        "role": "assistant",
                        "content": assistant_text
                    })

                    st.session_state.user_profile.increment_interaction()

                except Exception as e:
                    logger.error(f"Erro: {e}")
                    st.error(f"❌ Erro: {str(e)}")

                finally:
                    st.session_state.processing = False
                    st.rerun()


def render_curation_ui():
    """UI de curadoria moderna"""
    st.markdown("## 🤖 Curadoria com IA")
    
    doc_path = Path(config.DOCUMENTS_PATH)
    pdf_files = list(doc_path.glob("*.pdf")) if doc_path.exists() else []
    
    if not pdf_files:
        st.warning("⚠️ Nenhum PDF encontrado")
        return
    
    curated_files = get_curated_filenames()
    uncurated_files = [f for f in pdf_files if f.name not in curated_files]
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        render_metric_card("Total", str(len(pdf_files)), "PDFs")
    
    with col2:
        render_metric_card("Curados", str(len(curated_files)), "✅")
    
    with col3:
        render_metric_card("Pendentes", str(len(uncurated_files)), "⏳")
    
    if uncurated_files:
        if st.button("🚀 Curar Todos", type="primary"):
            from advanced_curator import get_advanced_curator
            
            with st.spinner("Curando..."):
                adv_curator = get_advanced_curator()
                for pdf_path in uncurated_files:
                    adv_curator.curate_document_with_ai(str(pdf_path))
                
                st.success(f"✅ {len(uncurated_files)} documentos curados!")
    else:
        st.success("✅ Todos os documentos curados!")


# ============================================================================
# SIDEBAR
# ============================================================================

def render_sidebar():
    """Sidebar premium (mantém controles)."""
    with st.sidebar:
        st.markdown("## ⚙️ Painel de Controle")

        # Tema
        current = st.session_state.get("ui_theme", "dark")
        light = st.toggle("🌗 Modo claro", value=(current == "light"))
        new_theme = "light" if light else "dark"
        if new_theme != current:
            st.session_state.ui_theme = new_theme
            st.rerun()

        st.markdown("---")

        profile = st.session_state.user_profile

        if profile.is_onboarding_complete():
            info = profile.get_info()
            st.markdown(f"""
            **👤 {info.get('nome', 'Usuário')}**  
            🎯 **Objetivo:** {info.get('objetivo', 'N/A')}  
            💬 **Interações:** {profile.get_stats().get('total_interactions', 0)}
            """)

            if st.button("✏️ Editar Perfil", use_container_width=True):
                profile.reset_onboarding()
                st.rerun()

        st.markdown("---")
        st.markdown("### 🚀 Setup")

        if st.button("⚡ Setup Completo", type="primary", use_container_width=True):
            run_full_setup()

        st.markdown("---")
        st.markdown("### 🧭 Navegação")

        pages = {
            "💬 Chat": "chat",
            "📊 Dashboard": "dashboard",
            "🤖 Curadoria": "curation"
        }

        for label, page_key in pages.items():
            if st.button(label, key=f"nav_{page_key}", use_container_width=True):
                st.session_state.current_page = page_key
                st.rerun()

        st.markdown("---")
        st.markdown("### ℹ️ Sistema")

        pdf_count = 0
        try:
            pdf_count = len(list(Path(config.DOCUMENTS_PATH).glob('*.pdf')))
        except Exception:
            pass

        st.markdown(f"""
        - **Versão:** {config.APP_VERSION}  
        - **Documentos:** {pdf_count}  
        - **Status:** {'✅' if st.session_state.rag_initialized else '⏳'}
        """)

        if st.button("🗑️ Limpar Chat", use_container_width=True):
            st.session_state.chat_history = []
            st.rerun()


# ============================================================================
# MAIN
# ============================================================================

def main():
    """Função principal"""
    inject_premium_css()
    initialize_session_state()
    render_sidebar()
    
    if not st.session_state.user_profile.is_onboarding_complete():
        render_onboarding()
        return
    
    if not st.session_state.auto_curation_done:
        auto_curate_on_startup()
        st.session_state.auto_curation_done = True
    
    if not st.session_state.rag_initialized:
        initialize_rag_on_startup()
    
    render_hero_header()
    
    page = st.session_state.current_page
    
    if page == "chat":
        render_chat_interface()
    elif page == "dashboard":
        render_dashboard()
    elif page == "curation":
        render_curation_ui()


if __name__ == "__main__":
    main()
