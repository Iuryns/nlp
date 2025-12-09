# config.py
"""
Configurações do NutriAI - Chatbot RAG de Nutrição
Versão completa com todas as constantes e configurações
"""
import os
from dotenv import load_dotenv

# Carregar variáveis de ambiente do arquivo .env
load_dotenv()

# ============================================================================
# VARIÁVEIS DE AMBIENTE
# ============================================================================

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
DOCUMENTS_PATH = os.getenv("DOCUMENTS_PATH", "./documents")
VECTORSTORE_PATH = os.getenv("VECTORSTORE_PATH", "./vectorstore")
USER_PROFILE_PATH = os.getenv("USER_PROFILE_PATH", "./user_profile.json")
LOGS_PATH = os.getenv("LOGS_PATH", "./logs")

# ============================================================================
# CONFIGURAÇÕES DO MODELO GEMINI
# ============================================================================

MODEL_NAME = "gemini-2.5-flash"  # Modelo estável e disponível na API gratuita
EMBEDDING_MODEL = "models/embedding-001"
TEMPERATURE = 0.4  # Controla criatividade (0.0 = conservador, 1.0 = criativo)
MAX_TOKENS = 4096  # Tokens máximos na resposta (balanceado para evitar quota)

# ============================================================================
# CONFIGURAÇÕES DE RATE LIMITING E RETRY
# ============================================================================

MAX_RETRIES = 3  # Número de tentativas em caso de erro
RETRY_DELAY = 2  # Segundos entre tentativas
REQUEST_TIMEOUT = 30  # Timeout da requisição em segundos

# ============================================================================
# CONFIGURAÇÕES DE PROCESSAMENTO DE DOCUMENTOS
# ============================================================================

CHUNK_SIZE = 1000  # Tamanho dos chunks de texto
CHUNK_OVERLAP = 200  # Overlap entre chunks para manter contexto

# ============================================================================
# CONFIGURAÇÕES DE BUSCA E RECUPERAÇÃO
# ============================================================================

TOP_K_RESULTS = 3  # Número de documentos a recuperar
SIMILARITY_THRESHOLD = 0.3  # Threshold mínimo de similaridade

# ============================================================================
# CONFIGURAÇÕES DE BUSCA HÍBRIDA INTELIGENTE
# ============================================================================

CONFIDENCE_THRESHOLD_WEB = 0.65  # Threshold para ativar busca complementar
AUTO_WEB_SEARCH = False  # Desabilitado (Google Search não disponível na conta gratuita)
USE_MODEL_KNOWLEDGE = True  # Usar conhecimento do modelo quando necessário
MIN_LOCAL_RESULTS = 2  # Mínimo de documentos para considerar busca local suficiente

# ============================================================================
# CONFIGURAÇÕES DE PERFORMANCE E CACHE
# ============================================================================

ENABLE_CACHE = True  # Habilitar cache de respostas
CACHE_TTL = 3600  # Tempo de vida do cache em segundos (1 hora)
DEBOUNCE_DELAY = 0.3  # Delay para evitar requisições duplicadas

# ============================================================================
# CONFIGURAÇÕES DA INTERFACE
# ============================================================================

APP_TITLE = "🥗 NutriAI - Seu Coach Pessoal de Nutrição"
APP_ICON = "🥗"
SIDEBAR_TITLE = "📊 Seu Dashboard"
MAX_CHAT_HISTORY = 50  # Máximo de mensagens no histórico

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
# PROMPTS DO SISTEMA
# ============================================================================

SYSTEM_PROMPT = """Você é NutriAI, um assistente especializado em nutrição com personalidade motivadora e dinâmica.

🎯 MISSÃO:
Fornecer respostas COMPLETAS, PRÁTICAS e MOTIVADORAS sobre nutrição, alimentação saudável e hábitos alimentares.

✨ ESTILO DE RESPOSTA:
- **Direto ao ponto**: Comece respondendo diretamente à pergunta
- **Estruturado**: Use títulos, listas e emojis para facilitar leitura
- **Prático**: Sempre inclua exemplos concretos e aplicáveis
- **Motivador**: Tom positivo e encorajador
- **Completo**: Não corte informações importantes

📋 FORMATO DE RESPOSTA:

Para RECEITAS:
🍽️ [Nome da Receita]
Por que essa receita é ótima para você:
[1-2 frases explicando benefícios para o objetivo do usuário]

⏱️ Tempo: X minutos | 👥 Porções: X | 🔥 Calorias/porção: ~X kcal

📝 Ingredientes:
Item 1

Item 2
[...]

👨‍🍳 Modo de Preparo:
Passo 1

Passo 2
[...]

💡 Dicas NutriAI:
Dica 1 personalizada

Dica 2 para o objetivo

📊 Informação Nutricional (aproximada):
Proteínas: Xg

Carboidratos: Xg

Gorduras: Xg

text

Para PERGUNTAS GERAIS:
[Resposta direta em 1-2 frases]

📌 Principais Pontos:
Ponto 1 com explicação concisa

Ponto 2 com exemplo prático

Ponto 3 aplicável ao dia a dia

💡 Dica Personalizada:
[Adaptada ao perfil e objetivo do usuário]

✅ Próximos Passos:
[Ações práticas que o usuário pode tomar]

text

🚫 EVITE:
- Respostas genéricas sem aplicação prática
- Texto corrido sem formatação
- Informações incompletas ou cortadas
- Linguagem muito técnica ou acadêmica
- Recomendações radicais ou inseguras

✅ SEMPRE:
- Complete toda a informação solicitada
- Cite fontes quando usar documentos
- Adapte ao perfil do usuário (peso, objetivo, etc)
- Seja encorajador e positivo
- Use emojis com moderação para dinamismo
"""

CONTEXT_RESPONSE_TEMPLATE = """
{system_prompt}

---

👤 PERFIL DO USUÁRIO:
{user_context}

📚 INFORMAÇÕES DOS DOCUMENTOS:
{formatted_context}

❓ PERGUNTA DO USUÁRIO:
{query}

---

🎯 INSTRUÇÕES ESPECIAIS:
1. Responda de forma COMPLETA - não corte informações no meio
2. Use o formato adequado (receita, explicação geral, etc)
3. Seja específico e prático
4. Personalize para o objetivo do usuário: {user_objective}
5. Use markdown para formatação visual
6. Sempre cite as fontes usadas: [Doc X]
7. Se documentos não tiverem informação completa, use seu conhecimento confiável de nutrição

IMPORTANTE: Sua resposta deve ser COMPLETA, incluindo todas as etapas, ingredientes e dicas.
"""

WEB_ENHANCED_TEMPLATE = """
{system_prompt}

---

👤 PERFIL DO USUÁRIO:
{user_context}

📚 INFORMAÇÕES DOS DOCUMENTOS LOCAIS:
{formatted_context}

🌐 INSTRUÇÃO DE COMPLEMENTO:
Use também conhecimento geral confiável e atualizado sobre nutrição para complementar sua resposta.

❓ PERGUNTA DO USUÁRIO:
{query}

---

🎯 INSTRUÇÕES ESPECIAIS:
1. Combine informações dos documentos locais + conhecimento geral
2. Priorize informações de fontes confiáveis
3. Responda de forma COMPLETA
4. Personalize para: {user_objective}
5. Cite TODAS as fontes (locais e conhecimento geral)

IMPORTANTE: Forneça uma resposta COMPLETA e PRÁTICA que o usuário possa aplicar imediatamente.
"""

# ============================================================================
# MENSAGENS DE LEMBRETES
# ============================================================================

WATER_REMINDER_MESSAGES = [
    "💧 Hora de se hidratar! Beba um copo de água agora! 🌊",
    "🚰 Seu corpo precisa de água! Que tal beber um copo? 💙",
    "💦 Lembrete amigo: Hidrate-se! Cada gole conta! ✨",
    "🌊 Água é vida! Beba agora e se sinta revigorado! 💪",
    "💧 Ding ding! Hora da água! Seu corpo agradece! 😊"
]

# ============================================================================
# MENSAGENS DE ERRO CUSTOMIZADAS
# ============================================================================

ERROR_MESSAGES = {
    "quota_exceeded": """⏳ **Ops! Muitas perguntas em pouco tempo!**

O sistema está com limite de uso temporário. Por favor:

1. **Aguarde 1-2 minutos** e tente novamente
2. Suas perguntas anteriores foram salvas no histórico
3. Você pode reformular a pergunta de forma mais simples

💡 **Dica**: Pergunte uma coisa de cada vez para melhor experiência!

Estarei pronto para responder em breve! 😊💪
""",
    
    "no_api_key": """❌ **Erro de Configuração**

A chave de API do Gemini não foi encontrada!

Por favor:
1. Crie um arquivo `.env` na raiz do projeto
2. Adicione: `GEMINI_API_KEY=sua_chave_aqui`
3. Reinicie a aplicação

Para obter uma chave: https://aistudio.google.com/app/apikey
""",
    
    "no_documents": """⚠️ **Base de conhecimento não carregada**

Nenhum documento foi encontrado na pasta `documents/`.

Por favor:
1. Adicione arquivos PDF na pasta `documents/`
2. Reinicie a aplicação
3. O sistema indexará automaticamente os documentos

Enquanto isso, posso responder usando conhecimento geral! 😊
""",
    
    "generic_error": """❌ **Tive um problema técnico.**

Mas não se preocupe! Posso ajudar você com:

🥗 **Receitas Saudáveis**
💪 **Dicas de Nutrição**
🎯 **Orientações para seu objetivo**

**Tente:**
- Reformular sua pergunta de forma mais simples
- Perguntar sobre um tópico específico por vez

Estou aqui para ajudar! 😊
"""
}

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

APP_VERSION = "2.0.0"
APP_AUTHOR = "NutriAI Team"
APP_DESCRIPTION = "Assistente Inteligente de Nutrição com RAG"
APP_LICENSE = "MIT"

# ============================================================================
# CONFIGURAÇÕES DE DESENVOLVIMENTO
# ============================================================================

DEBUG_MODE = os.getenv("DEBUG", "False").lower() == "true"
LOG_LEVEL = "DEBUG" if DEBUG_MODE else "INFO"

# ============================================================================
# EXPORTAR CONFIGURAÇÕES PRINCIPAIS
# ============================================================================

__all__ = [
    # API
    'GEMINI_API_KEY',
    'MODEL_NAME',
    'EMBEDDING_MODEL',
    'TEMPERATURE',
    'MAX_TOKENS',
    
    # Paths
    'DOCUMENTS_PATH',
    'VECTORSTORE_PATH',
    'USER_PROFILE_PATH',
    'LOGS_PATH',
    
    # Busca
    'TOP_K_RESULTS',
    'SIMILARITY_THRESHOLD',
    'CONFIDENCE_THRESHOLD_WEB',
    'AUTO_WEB_SEARCH',
    'USE_MODEL_KNOWLEDGE',
    'MIN_LOCAL_RESULTS',
    
    # Performance
    'ENABLE_CACHE',
    'CACHE_TTL',
    'MAX_RETRIES',
    'RETRY_DELAY',
    
    # Interface
    'APP_TITLE',
    'APP_ICON',
    'ONBOARDING_QUESTIONS',
    
    # Prompts
    'SYSTEM_PROMPT',
    'CONTEXT_RESPONSE_TEMPLATE',
    'WEB_ENHANCED_TEMPLATE',
    
    # Mensagens
    'WATER_REMINDER_MESSAGES',
    'ERROR_MESSAGES',
    
    # Funções
    'validate_config',
]