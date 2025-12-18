# config.py
"""
Configurações Centralizadas do Sistema NutriAI RAG
Versão TCC: 3.0 - Configuração Completa e Otimizada
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Carregar variáveis de ambiente do arquivo .env (se existir)
load_dotenv()

# ============================================================================
# GOOGLE GEMINI API
# ============================================================================

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "AIzaSyD-9tSrke98FVfKNNhfJC_RzLIHZ-vpy-4")
GOOGLE_API_KEY = GEMINI_API_KEY  # Alias para compatibilidade
GEMINI_MODEL = "gemini-2.5-flash"

# Modelos alternativos
GEMINI_PRO_MODEL = "ggemini-2.5-flash"
GEMINI_FLASH_MODEL = "gemini-2.5-flash"

# ============================================================================
# EMBEDDINGS
# ============================================================================

EMBEDDINGS_MODEL = "sentence-transformers/paraphrase-multilingual-mpnet-base-v2"

# Modelos alternativos (caso queira experimentar)
# EMBEDDINGS_MODEL = "sentence-transformers/all-MiniLM-L6-v2"  # Mais rápido
# EMBEDDINGS_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"  # Menor

# ============================================================================
# PATHS - Diretórios do Sistema
# ============================================================================

# Diretório base
BASE_DIR = Path(__file__).parent

# Diretórios principais
DOCUMENTS_PATH = str(BASE_DIR / "documents")
VECTORSTORE_PATH = str(BASE_DIR / "vectorstore")
LOGS_PATH = str(BASE_DIR / "logs")
CACHE_PATH = str(BASE_DIR / "cache")
DATA_PATH = str(BASE_DIR / "data")

# Arquivos de dados
USER_PROFILE_FILE = str(BASE_DIR / "user_profile.json")
USER_PROFILE_PATH = USER_PROFILE_FILE  # Alias
DOCUMENTS_METADATA_FILE = str(BASE_DIR / "documents_metadata.json")
CACHE_FILE = str(BASE_DIR / CACHE_PATH / "rag_cache.json")

# Criar diretórios se não existirem
for path in [DOCUMENTS_PATH, LOGS_PATH, CACHE_PATH, DATA_PATH, VECTORSTORE_PATH]:
    Path(path).mkdir(parents=True, exist_ok=True)

# ============================================================================
# VALIDAÇÃO DE CITAÇÕES
# ============================================================================

MIN_CITATIONS_REQUIRED = 1  # Mínimo de citações por resposta
MAX_UNCITED_SENTENCES = 2   # Máximo de frases sem citação permitidas
CITATION_VALIDATION_ENABLED = True  # Validar se citações são verdadeiras
MIN_GROUNDING_SCORE = 0.7  # Score mínimo para considerar resposta bem fundamentada

# ============================================================================
# CHUNKING - Configurações de Divisão de Documentos
# ============================================================================

CHUNK_SIZE = 500  # Tamanho do chunk em caracteres
CHUNK_OVERLAP = 100  # Overlap entre chunks

# Alternativas para experimentar:
# Chunks menores (mais precisos, mais chunks)
# CHUNK_SIZE = 500
# CHUNK_OVERLAP = 100

# Chunks maiores (mais contexto, menos chunks)
# CHUNK_SIZE = 1500
# CHUNK_OVERLAP = 300

# ============================================================================
# RETRIEVAL - Configurações de Busca
# ============================================================================

TOP_K_DOCUMENTS = 2  # Número de documentos a recuperar
SIMILARITY_THRESHOLD = 0.7  # Threshold mínimo de similaridade (0.0 a 1.0)

# Para respostas mais conservadoras (menos documentos, mais relevantes):
# TOP_K_DOCUMENTS = 3
# SIMILARITY_THRESHOLD = 0.7

# Para respostas mais abrangentes (mais documentos):
# TOP_K_DOCUMENTS = 10
# SIMILARITY_THRESHOLD = 0.3

# ============================================================================
# PROMPTS - Templates de Instrução para o LLM
# ============================================================================

GROUNDED_PROMPT_TEMPLATE = """
Você é NutriAI, um assistente especializado em nutrição baseado em evidências científicas.

**REGRA FUNDAMENTAL:** Responda APENAS com base nos documentos fornecidos abaixo. 
Cite TODAS as informações usando [Doc X].

---
**DOCUMENTOS DISPONÍVEIS:**
{contexto_documentos}

---
**PERFIL DO USUÁRIO:**
{contexto_usuario}

---
**PERGUNTA DO USUÁRIO:**
{pergunta}

---
**INSTRUÇÕES RIGOROSAS:**
1. Responda EXCLUSIVAMENTE com base nas informações fornecidas nos documentos acima
2. SEMPRE cite os documentos usando o formato [Doc X] onde X é o número do documento
3. Se não houver informação suficiente no contexto, diga claramente que não há dados suficientes
4. Seja preciso, objetivo e use linguagem clara e acessível
5. Priorize informações de documentos com nível de evidência mais alto (A > B > C > D)
6. Estruture a resposta de forma clara com títulos, parágrafos e tópicos quando apropriado
7. Se houver dados conflitantes entre documentos, mencione isso
8. Seja motivador e encorajador no tom, mas mantenha o rigor científico
9. Personalize a resposta para o perfil do usuário quando possível
10. Use emojis com moderação para tornar a leitura mais agradável

**IMPORTANTE:** 
- Nunca forneça informações que não estejam explicitamente nos documentos fornecidos
- Cada afirmação factual DEVE ter uma citação [Doc X]
- Se os documentos não tiverem a informação, use a mensagem de abstenção

**RESPONDA AGORA:**
"""

ABSTENTION_MESSAGE = """
Desculpe, não encontrei informações suficientes nos documentos científicos disponíveis para responder sua pergunta com segurança e precisão. 📚

**Posso ajudá-lo com temas como:**
- Princípios de alimentação saudável
- Nutrição esportiva e performance
- Planejamento de refeições equilibradas
- Educação alimentar e nutricional
- Macronutrientes e micronutrientes
- Orientações nutricionais baseadas em evidências
- Receitas saudáveis e nutritivas
- Cálculos nutricionais personalizados

**Por favor:**
- Reformule sua pergunta de forma mais específica
- Pergunte sobre outro tema relacionado à nutrição
- Seja mais detalhado sobre o que você gostaria de saber

Estou aqui para ajudar! 😊
"""

CONTEXT_ENRICHMENT_TEMPLATE = """
Com base no perfil do usuário:
- Idade: {idade} anos
- Peso: {peso} kg
- Altura: {altura} cm
- Sexo: {sexo}
- Nível de atividade: {nivel_atividade}
- Objetivo: {objetivo}

E considerando as informações dos documentos científicos, forneça orientações personalizadas e práticas.
"""

# ============================================================================
# CACHE - Sistema de Cache Inteligente
# ============================================================================

CACHE_ENABLED = True  # Habilitar/desabilitar cache
CACHE_SIMILARITY_THRESHOLD = 0.90  # 90% de similaridade para considerar cache hit
CACHE_TTL_HOURS = 168  # Tempo de vida: 7 dias (168 horas)
CACHE_MAX_SIZE = 1000  # Máximo de entradas no cache

# Para cache mais agressivo (aceita queries mais diferentes):
# CACHE_SIMILARITY_THRESHOLD = 0.85

# Para cache mais conservador (só queries muito similares):
# CACHE_SIMILARITY_THRESHOLD = 0.95

# ============================================================================
# CURADORIA DE DOCUMENTOS
# ============================================================================

# Níveis de evidência e seus scores
EVIDENCE_LEVELS = {
    'A': 1.0,  # Guidelines oficiais, revisões sistemáticas, meta-análises
    'B': 0.8,  # Livros acadêmicos, artigos peer-reviewed
    'C': 0.6,  # Teses, dissertações, capítulos de livro
    'D': 0.4   # Outros documentos técnicos
}

# Áreas temáticas disponíveis
NUTRITION_AREAS = {
    'nutrição_geral': 'Nutrição Geral',
    'nutrição_esportiva': 'Nutrição Esportiva',
    'nutrição_clínica': 'Nutrição Clínica',
    'educação_alimentar_nutricional': 'Educação Alimentar e Nutricional'
}

# ============================================================================
# LOGGING - Configurações de Log
# ============================================================================

LOG_LEVEL = "INFO"  # DEBUG, INFO, WARNING, ERROR, CRITICAL
LOG_FORMAT = "%(levelname)s:%(name)s:%(message)s"
LOG_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

# Arquivos de log
CONVERSATION_LOG_FILE = str(Path(LOGS_PATH) / "conversations.json")
ERROR_LOG_FILE = str(Path(LOGS_PATH) / "errors.log")
METRICS_LOG_FILE = str(Path(LOGS_PATH) / "metrics.json")

# ============================================================================
# INTERFACE - Configurações do Streamlit
# ============================================================================

APP_TITLE = "🥗 NutriAI - Assistente Nutricional Inteligente"
APP_ICON = "🥗"
APP_LAYOUT = "wide"

# Temas
THEME_COLORS = {
    'primary': '#2E7D32',    # Verde principal
    'secondary': '#66BB6A',  # Verde claro
    'accent': '#FFA726',     # Laranja
    'background': '#F5F5F5', # Cinza claro
    'text': '#212121'        # Preto
}

# ============================================================================
# PERFORMANCE - Otimizações
# ============================================================================

# Batch processing
EMBEDDING_BATCH_SIZE = 32
INDEXING_BATCH_SIZE = 100

# Paralelização
MAX_WORKERS = 4  # Threads para processamento paralelo

# Timeouts
API_TIMEOUT = 30  # Timeout para chamadas API (segundos)
VECTORSTORE_TIMEOUT = 10  # Timeout para operações no vector store

# ============================================================================
# SAÚDE E CÁLCULOS
# ============================================================================

# Fórmulas de TMB (Taxa Metabólica Basal)
TMB_FORMULA = "mifflin"  # "mifflin" ou "harris"

# Níveis de atividade física (multiplicadores)
ACTIVITY_LEVELS = {
    'sedentario': 1.2,
    'leve': 1.375,
    'moderado': 1.55,
    'intenso': 1.725,
    'muito_intenso': 1.9
}

# Macros padrão (% de calorias)
DEFAULT_MACROS = {
    'proteinas': 0.30,     # 30%
    'carboidratos': 0.50,  # 50%
    'gorduras': 0.20       # 20%
}

# ============================================================================
# VALIDAÇÕES E LIMITES
# ============================================================================

# Limites para perfil do usuário
MIN_AGE = 10
MAX_AGE = 120
MIN_WEIGHT = 20   # kg
MAX_WEIGHT = 300  # kg
MIN_HEIGHT = 50   # cm
MAX_HEIGHT = 250  # cm

# Limites para metas calóricas
MIN_CALORIES = 1000
MAX_CALORIES = 5000

# ============================================================================
# ONBOARDING - Perguntas para Configuração do Perfil do Usuário
# ============================================================================

ONBOARDING_QUESTIONS = [
    {
        'key': 'nome',
        'question': '👋 Olá! Qual é o seu nome?',
        'type': 'text',
        'validation': lambda x: len(x) > 0,
        'error_message': 'Por favor, digite seu nome'
    },
    {
        'key': 'idade',
        'question': '🎂 Quantos anos você tem?',
        'type': 'number',
        'validation': lambda x: MIN_AGE <= x <= MAX_AGE,
        'error_message': f'Idade deve estar entre {MIN_AGE} e {MAX_AGE} anos',
        'min_value': MIN_AGE,
        'max_value': MAX_AGE,
        'step': 1
    },
    {
        'key': 'genero',
        'question': '⚧ Qual é o seu gênero?',
        'type': 'select',
        'options': ['Masculino', 'Feminino', 'Outro', 'Prefiro não informar'],
        'validation': lambda x: x in ['Masculino', 'Feminino', 'Outro', 'Prefiro não informar'],
        'error_message': 'Selecione uma opção válida'
    },
    {
        'key': 'peso',
        'question': '⚖️ Qual é o seu peso atual? (em kg)',
        'type': 'number',
        'validation': lambda x: MIN_WEIGHT <= x <= MAX_WEIGHT,
        'error_message': f'Peso deve estar entre {MIN_WEIGHT}kg e {MAX_WEIGHT}kg',
        'min_value': float(MIN_WEIGHT),
        'max_value': float(MAX_WEIGHT),
        'step': 0.1
    },
    {
        'key': 'altura',
        'question': '📏 Qual é a sua altura? (em cm)',
        'type': 'number',
        'validation': lambda x: MIN_HEIGHT <= x <= MAX_HEIGHT,
        'error_message': f'Altura deve estar entre {MIN_HEIGHT}cm e {MAX_HEIGHT}cm',
        'min_value': float(MIN_HEIGHT),
        'max_value': float(MAX_HEIGHT),
        'step': 1.0
    },
    {
        'key': 'objetivo',
        'question': '🎯 Qual é o seu objetivo principal?',
        'type': 'select',
        'options': [
            'Perder peso de forma saudável',
            'Ganhar massa muscular',
            'Manter o peso atual',
            'Melhorar alimentação e saúde geral',
            'Nutrição esportiva e performance'
        ],
        'validation': lambda x: len(x) > 0,
        'error_message': 'Selecione um objetivo'
    },
    {
        'key': 'nivel_atividade',
        'question': '🏃 Qual é o seu nível de atividade física?',
        'type': 'select',
        'options': [
            'Sedentário (pouco ou nenhum exercício)',
            'Leve (exercício 1-3 dias/semana)',
            'Moderado (exercício 3-5 dias/semana)',
            'Intenso (exercício 6-7 dias/semana)',
            'Muito intenso (atleta, 2x por dia)'
        ],
        'validation': lambda x: len(x) > 0,
        'error_message': 'Selecione um nível de atividade'
    }
]

# Mapeamento de níveis de atividade para multiplicadores
ACTIVITY_LEVEL_MAP = {
    'Sedentário (pouco ou nenhum exercício)': 'sedentario',
    'Leve (exercício 1-3 dias/semana)': 'leve',
    'Moderado (exercício 3-5 dias/semana)': 'moderado',
    'Intenso (exercício 6-7 dias/semana)': 'intenso',
    'Muito intenso (atleta, 2x por dia)': 'muito_intenso'
}

# Mapeamento de objetivos
OBJECTIVE_MAP = {
    'Perder peso de forma saudável': 'perder_peso',
    'Ganhar massa muscular': 'ganhar_massa',
    'Manter o peso atual': 'manter_peso',
    'Melhorar alimentação e saúde geral': 'saude_geral',
    'Nutrição esportiva e performance': 'performance'
}

# ============================================================================
# FEATURES FLAGS - Habilitar/Desabilitar Funcionalidades
# ============================================================================

ENABLE_USER_PROFILE = True
ENABLE_HEALTH_CALCULATOR = True
ENABLE_MEAL_PLANNER = True
ENABLE_RECIPE_GENERATOR = True
ENABLE_CITATION_VALIDATION = True
ENABLE_CONVERSATION_HISTORY = True
ENABLE_METRICS_TRACKING = True
ENABLE_CACHE = True

# ============================================================================
# DESENVOLVIMENTO E DEBUG
# ============================================================================

DEBUG_MODE = False  # Modo debug (logs extras)
SHOW_RETRIEVAL_DOCS = False  # Mostrar documentos recuperados na interface
SHOW_CONFIDENCE_SCORES = True  # Mostrar scores de confiança
SHOW_CACHE_STATUS = True  # Mostrar se resposta veio do cache

# ============================================================================
# VERSÃO
# ============================================================================

APP_VERSION = "3.0.0"
APP_BUILD_DATE = "2025-12-17"
APP_AUTHOR = "NutriAI Team - TCC"

# ============================================================================
# MENSAGENS DO SISTEMA
# ============================================================================

WELCOME_MESSAGE = """
👋 **Bem-vindo ao NutriAI!**

Sou seu assistente nutricional baseado em evidências científicas.

**Minhas capacidades:**
- 📚 Respostas fundamentadas em documentos científicos curados
- 🎯 Orientações personalizadas com base no seu perfil
- 🔬 Citações de fontes confiáveis
- 🥗 Sugestões de refeições e receitas
- 📊 Cálculos nutricionais personalizados
- ⚡ Respostas rápidas com cache inteligente

**Como começar:**
1. Configure seu perfil na barra lateral ➡️
2. Faça perguntas sobre nutrição
3. Receba orientações baseadas em evidências científicas

Vamos começar sua jornada para uma alimentação mais saudável? 🚀
"""

ERROR_MESSAGE = """
⚠️ **Ops! Algo deu errado ao processar sua pergunta.**

Por favor, tente:
- ✏️ Reformular a pergunta de forma mais clara
- 🎯 Ser mais específico sobre o que você quer saber
- 🔄 Tentar novamente em alguns segundos
- 📶 Verificar sua conexão com a internet

Se o problema persistir, entre em contato com o suporte.
"""

# ============================================================================
# EXPORTAR TODAS AS CONFIGURAÇÕES
# ============================================================================

__all__ = [
    # API
    'GEMINI_API_KEY',
    'GOOGLE_API_KEY',
    'GEMINI_MODEL',
    'EMBEDDINGS_MODEL',
    
    # Paths
    'DOCUMENTS_PATH',
    'VECTORSTORE_PATH',
    'LOGS_PATH',
    'CACHE_PATH',
    'USER_PROFILE_PATH',
    
    # Chunking
    'CHUNK_SIZE',
    'CHUNK_OVERLAP',
    
    # Retrieval
    'TOP_K_DOCUMENTS',
    'SIMILARITY_THRESHOLD',
    
    # Prompts
    'GROUNDED_PROMPT_TEMPLATE',
    'ABSTENTION_MESSAGE',
    'CONTEXT_ENRICHMENT_TEMPLATE',
    
    # Validação
    'MIN_CITATIONS_REQUIRED',
    'MAX_UNCITED_SENTENCES',
    'CITATION_VALIDATION_ENABLED',
    'MIN_GROUNDING_SCORE',
    
    # Cache
    'CACHE_ENABLED',
    'CACHE_SIMILARITY_THRESHOLD',
    'CACHE_TTL_HOURS',
    'CACHE_MAX_SIZE',
    
    # Curadoria
    'EVIDENCE_LEVELS',
    'NUTRITION_AREAS',
    
    # Logging
    'LOG_LEVEL',
    'LOG_FORMAT',
    'CONVERSATION_LOG_FILE',
    
    # App
    'APP_TITLE',
    'APP_VERSION',
    'WELCOME_MESSAGE',
    'ERROR_MESSAGE',
    
    # Saúde
    'ACTIVITY_LEVELS',
    'DEFAULT_MACROS',
    'MIN_AGE',
    'MAX_AGE',
    'MIN_WEIGHT',
    'MAX_WEIGHT',
    'MIN_HEIGHT',
    'MAX_HEIGHT',
    
    # Onboarding
    'ONBOARDING_QUESTIONS',
    'ACTIVITY_LEVEL_MAP',
    'OBJECTIVE_MAP',
    
    # Features
    'ENABLE_CITATION_VALIDATION',
    'ENABLE_CACHE',
    'ENABLE_USER_PROFILE',
    
    # Debug
    'DEBUG_MODE',
    'SHOW_CONFIDENCE_SCORES',
    'SHOW_CACHE_STATUS'
]


# ============================================================================
# FUNÇÕES AUXILIARES
# ============================================================================

def get_config_summary() -> dict:
    """Retorna resumo das configurações ativas"""
    return {
        'app_version': APP_VERSION,
        'gemini_model': GEMINI_MODEL,
        'embeddings_model': EMBEDDINGS_MODEL,
        'cache_enabled': CACHE_ENABLED,
        'citation_validation': CITATION_VALIDATION_ENABLED,
        'top_k_documents': TOP_K_DOCUMENTS,
        'similarity_threshold': SIMILARITY_THRESHOLD,
        'debug_mode': DEBUG_MODE
    }


def validate_config() -> list:
    """Valida configurações essenciais"""
    issues = []
    
    # Validar API Key
    if not GEMINI_API_KEY or GEMINI_API_KEY == "":
        issues.append("❌ GEMINI_API_KEY não configurada")
    
    # Validar paths
    if not Path(DOCUMENTS_PATH).exists():
        issues.append(f"⚠️ Pasta de documentos não existe: {DOCUMENTS_PATH}")
    
    if not Path(VECTORSTORE_PATH).exists():
        issues.append(f"⚠️ Pasta do vector store não existe: {VECTORSTORE_PATH}")
    
    # Validar valores
    if CHUNK_SIZE <= 0:
        issues.append("❌ CHUNK_SIZE deve ser positivo")
    
    if not 0 <= SIMILARITY_THRESHOLD <= 1:
        issues.append("❌ SIMILARITY_THRESHOLD deve estar entre 0 e 1")
    
    if not 0 <= CACHE_SIMILARITY_THRESHOLD <= 1:
        issues.append("❌ CACHE_SIMILARITY_THRESHOLD deve estar entre 0 e 1")
    
    return issues


# Executar validação ao importar (opcional)
if __name__ == "__main__":
    print("=" * 80)
    print("🔧 CONFIGURAÇÕES DO NUTRIAI")
    print("=" * 80)
    
    # Mostrar resumo
    summary = get_config_summary()
    print("\n📋 Resumo das Configurações:")
    for key, value in summary.items():
        print(f"  • {key}: {value}")
    
    # Validar
    print("\n✅ Validando configurações...")
    issues = validate_config()
    
    if issues:
        print("\n⚠️ Problemas encontrados:")
        for issue in issues:
            print(f"  {issue}")
    else:
        print("\n✅ Todas as configurações estão OK!")
    
    print("\n" + "=" * 80)
