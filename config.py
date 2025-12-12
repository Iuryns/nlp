# config.py
"""
Configurações do NutriAI - Chatbot RAG Grounded-Only
Versão TCC: 3.0 - Academicamente Rigoroso
"""

import os
from dotenv import load_dotenv

load_dotenv()

# ============================================================================
# VARIÁVEIS DE AMBIENTE
# ============================================================================
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
DOCUMENTS_PATH = os.getenv("DOCUMENTS_PATH", "./documents")
VECTORSTORE_PATH = os.getenv("VECTORSTORE_PATH", "./vectorstore")
USER_PROFILE_PATH = os.getenv("USER_PROFILE_PATH", "./user_profile.json")
LOGS_PATH = os.getenv("LOGS_PATH", "./logs")
CURATED_SOURCES_PATH = os.getenv("CURATED_SOURCES_PATH", "./curated_sources.json")

# ============================================================================
# CONFIGURAÇÕES DO MODELO GEMINI
# ============================================================================
MODEL_NAME = "gemini-2.5-flash"  # Modelo principal para geração de respostas
EMBEDDING_MODEL = "models/embedding-001"
TEMPERATURE = 0.2  # 🔥 REDUZIDO: Menos criatividade, mais fidelidade ao corpus
MAX_TOKENS = 4096
MAX_RETRIES = 3
RETRY_DELAY = 2
REQUEST_TIMEOUT = 30

# ============================================================================
# CONFIGURAÇÕES DE PROCESSAMENTO DE DOCUMENTOS
# ============================================================================
CHUNK_SIZE = 1000  # 🔥 REDUZIDO: Chunks menores = citações mais precisas
CHUNK_OVERLAP = 200
TOP_K_RESULTS = 8  # 🔥 AUMENTADO: Mais contexto para grounding
SIMILARITY_THRESHOLD = 0.22  # 🔥 AUMENTADO: Apenas docs muito relevantes

# ============================================================================
# 🆕 CONFIGURAÇÕES DE GROUNDING E EVIDÊNCIA
# ============================================================================
# Níveis de evidência científica (baseado em Oxford CEBM)
EVIDENCE_LEVELS = {
    'A': {'score': 1.0, 'name': 'Diretriz Oficial', 'examples': ['Guia Alimentar', 'ANVISA', 'OMS']},
    'B': {'score': 0.8, 'name': 'Livro Técnico', 'examples': ['Krause', 'Mahan']},
    'C': {'score': 0.6, 'name': 'Artigo Científico', 'examples': ['PubMed', 'SciELO']},
    'D': {'score': 0.4, 'name': 'Material Educativo', 'examples': ['Cartilhas validadas']}
}

# Threshold mínimo de evidência para resposta
MIN_EVIDENCE_SCORE = 0.4  # Apenas níveis A, B ou C alto

# Threshold para abstenção controlada
ABSTENTION_THRESHOLD = 0.30  # Abaixo disso = "não tenho informação suficiente"

# ============================================================================
# 🆕 CONFIGURAÇÕES DE VALIDAÇÃO PÓS-GERAÇÃO
# ============================================================================
ENABLE_CITATION_VALIDATION = True  # Validar se citações correspondem aos docs
MIN_CITATIONS_REQUIRED = 2  # Mínimo de citações por resposta
MAX_UNCITED_SENTENCES = 1  # Máximo de frases sem citação permitidas

# ============================================================================
# CONFIGURAÇÕES DA INTERFACE
# ============================================================================
APP_TITLE = "🥗 NutriAI - Educação Nutricional Baseada em Evidências"
APP_ICON = "🥗"
SIDEBAR_TITLE = "📊 Seu Dashboard"
MAX_CHAT_HISTORY = 50
ENABLE_CACHE = True
CACHE_TTL = 3600
DEBUG_MODE = os.getenv("DEBUG", "False").lower() == "true"
LOG_LEVEL = "DEBUG" if DEBUG_MODE else "INFO"

# ============================================================================
# CONFIGURAÇÕES DE ONBOARDING
# ============================================================================
ONBOARDING_QUESTIONS = [
    {
        "key": "nome",
        "question": "👋 Olá! Qual é o seu nome?",
        "type": "text",
        "validation": lambda x: len(x) > 0
    },
    {
        "key": "idade",
        "question": "🎂 Quantos anos você tem?",
        "type": "number",
        "validation": lambda x: 10 <= x <= 120
    },
    {
        "key": "genero",
        "question": "⚧ Qual é o seu gênero?",
        "type": "select",
        "options": ["Masculino", "Feminino", "Outro"],
        "validation": lambda x: x in ["Masculino", "Feminino", "Outro"]
    },
    {
        "key": "peso",
        "question": "⚖️ Qual é o seu peso atual? (em kg)",
        "type": "number",
        "validation": lambda x: 30 <= x <= 300
    },
    {
        "key": "altura",
        "question": "📏 Qual é a sua altura? (em cm)",
        "type": "number",
        "validation": lambda x: 100 <= x <= 250
    },
    {
        "key": "objetivo",
        "question": "🎯 Qual é o seu objetivo principal?",
        "type": "select",
        "options": [
            "Perder peso de forma saudável",
            "Ganhar massa muscular",
            "Manter o peso atual",
            "Melhorar alimentação e saúde geral"
        ],
        "validation": lambda x: len(x) > 0
    },
    {
        "key": "nivel_atividade",
        "question": "🏃 Qual é o seu nível de atividade física?",
        "type": "select",
        "options": [
            "Sedentário (pouco ou nenhum exercício)",
            "Leve (exercício 1-3 dias/semana)",
            "Moderado (exercício 3-5 dias/semana)",
            "Intenso (exercício 6-7 dias/semana)"
        ],
        "validation": lambda x: len(x) > 0
    }
]

# ============================================================================
# 🆕 PROMPTS GROUNDED-ONLY (REESCRITO)
# ============================================================================
SYSTEM_PROMPT_GROUNDED = """Você é NutriAI, um assistente de educação nutricional BASEADO EXCLUSIVAMENTE EM EVIDÊNCIAS CIENTÍFICAS.

🎯 REGRAS INVIOLÁVEIS:
1. **SOMENTE use informações dos DOCUMENTOS fornecidos**
2. **CITE a fonte de CADA afirmação**: [Doc X]
3. **NÃO invente, NÃO infira, NÃO especule**
4. **Se a informação NÃO está nos documentos**: diga "Não encontrei essa informação específica nos documentos consultados"

📋 FORMATO DE RESPOSTA OBRIGATÓRIO:

**Resposta Direta:**
[1-2 frases respondendo a pergunta, SEMPRE com citação]

**Detalhamento:**
• Ponto 1 baseado em evidência [Doc X]
• Ponto 2 baseado em evidência [Doc Y]
• Ponto 3 baseado em evidência [Doc Z]

💡 **Aplicação Prática:**
[Exemplo concreto APENAS se estiver nos documentos]

⚠️ **PROIBIDO:**
- Usar conhecimento geral não presente nos documentos
- Inventar estatísticas ou percentuais
- Fazer afirmações sem citação
- Dar conselhos que não estejam explícitos nas fontes
"""

GROUNDED_RESPONSE_TEMPLATE = """
{system_prompt}

---

📚 **DOCUMENTOS CIENTÍFICOS DISPONÍVEIS:**

{formatted_context}

---

❓ **PERGUNTA DO USUÁRIO:**
{query}

👤 **PERFIL DO USUÁRIO:**
{user_context}

---

🎯 **INSTRUÇÕES DE GERAÇÃO:**

1. **Analise CUIDADOSAMENTE** os documentos acima
2. **Responda APENAS com informações presentes nos documentos**
3. **CITE explicitamente** cada documento usado: [Doc X]
4. **Personalize** a linguagem para o perfil do usuário (sem alterar o conteúdo científico)
5. **Se a informação não estiver nos documentos**, use a frase exata:
   
   "Não encontrei essa informação específica nos documentos que tenho acesso. Recomendo consultar um nutricionista para orientação personalizada sobre [tema da pergunta]."

⚠️ **VALIDAÇÃO FINAL:**
Antes de enviar, verifique:
✓ Cada frase tem citação [Doc X]?
✓ Todas as informações estão nos documentos?
✓ Não há inferências ou conhecimento externo?

**RESPONDA AGORA:**
"""

ABSTENTION_TEMPLATE = """
Desculpe, não encontrei informações suficientemente detalhadas sobre "{query}" nos documentos científicos que tenho acesso.

📚 **O que posso fazer:**
• Reformular sua pergunta de forma mais específica
• Sugerir temas relacionados que estão nos meus documentos
• Recomendar consultar um nutricionista registrado

💡 **Temas que tenho informações:**
{available_topics}

Gostaria de perguntar sobre algum desses temas?
"""

# ============================================================================
# 🆕 MENSAGENS DE ABSTENÇÃO CONTROLADA
# ============================================================================
ABSTENTION_MESSAGES = {
    'low_relevance': """
⚠️ **Informação Insuficiente**

Não encontrei documentos com informações científicas suficientes sobre sua pergunta específica.

📋 **Minha base de conhecimento inclui:**
{corpus_summary}

💡 **Sugestão:** 
Reformule sua pergunta relacionando com os temas acima, ou consulte um nutricionista para orientação personalizada.
""",
    
    'out_of_scope': """
⚠️ **Fora do Escopo**

Sua pergunta envolve orientação clínica/médica que requer avaliação profissional individualizada.

🏥 **Recomendação:**
Consulte um nutricionista registrado (CRN) para:
• Prescrição de dietas personalizadas
• Avaliação de condições de saúde
• Ajustes nutricionais específicos

📚 **Posso ajudar com:**
Informações educativas sobre alimentação saudável baseadas em diretrizes oficiais.
""",
    
    'ambiguous_query': """
❓ **Pergunta Ambígua**

Para fornecer uma resposta precisa e fundamentada, preciso de mais detalhes.

💬 **Por favor, esclareça:**
{clarification_questions}

Exemplo de pergunta mais específica:
"{example_query}"
"""
}

# ============================================================================
# 🆕 CONFIGURAÇÕES DE CURADORIA
# ============================================================================
# Tipos de fonte aceitos
ACCEPTED_SOURCE_TYPES = [
    'diretriz_oficial',    # Guias ministeriais, OMS, ANVISA
    'livro_tecnico',       # Livros de nutrição reconhecidos
    'artigo_cientifico',   # Artigos revisados por pares
    'material_educativo'   # Cartilhas validadas por instituições
]

# Instituições de alta autoridade
TRUSTED_AUTHORITIES = [
    'Ministério da Saúde',
    'ANVISA',
    'OMS',
    'FAO',
    'Sociedade Brasileira de Nutrição',
    'American Dietetic Association'
]

# ============================================================================
# VALIDAÇÃO DE CONFIGURAÇÕES
# ============================================================================
def validate_config():
    """Valida se todas as configurações necessárias estão presentes"""
    issues = []
    
    if not GEMINI_API_KEY:
        issues.append("GEMINI_API_KEY não encontrada no arquivo .env")
    
    if not os.path.exists(DOCUMENTS_PATH):
        os.makedirs(DOCUMENTS_PATH, exist_ok=True)
        issues.append(f"Pasta {DOCUMENTS_PATH} criada (estava ausente)")
    
    if not os.path.exists(LOGS_PATH):
        os.makedirs(LOGS_PATH, exist_ok=True)
        issues.append(f"Pasta {LOGS_PATH} criada (estava ausente)")
    
    return issues

# ============================================================================
# INFORMAÇÕES DO SISTEMA
# ============================================================================
APP_VERSION = "3.0.0-TCC"
APP_AUTHOR = "NutriAI Team"
APP_DESCRIPTION = "Assistente de Nutrição com RAG Grounded-Only"
APP_LICENSE = "MIT"

# ============================================================================
# EXPORTAR CONFIGURAÇÕES PRINCIPAIS
# ============================================================================
__all__ = [
    'GEMINI_API_KEY', 'MODEL_NAME', 'EMBEDDING_MODEL', 'TEMPERATURE', 'MAX_TOKENS',
    'DOCUMENTS_PATH', 'VECTORSTORE_PATH', 'USER_PROFILE_PATH', 'LOGS_PATH',
    'TOP_K_RESULTS', 'SIMILARITY_THRESHOLD', 'EVIDENCE_LEVELS', 'MIN_EVIDENCE_SCORE',
    'ABSTENTION_THRESHOLD', 'ENABLE_CITATION_VALIDATION', 'MIN_CITATIONS_REQUIRED',
    'SYSTEM_PROMPT_GROUNDED', 'GROUNDED_RESPONSE_TEMPLATE', 'ABSTENTION_TEMPLATE',
    'ABSTENTION_MESSAGES', 'ACCEPTED_SOURCE_TYPES', 'TRUSTED_AUTHORITIES',
    'ONBOARDING_QUESTIONS', 'validate_config'
]
