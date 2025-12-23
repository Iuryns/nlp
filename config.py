# config.py
"""
Configurações Centralizadas do Sistema NutriAI RAG
Versão TCC: 4.3 - COMPLETO COM CONSTANTES DE VALIDAÇÃO
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Carregar variáveis de ambiente do arquivo .env (se existir)
load_dotenv()

# ============================================================================
# GOOGLE GEMINI API
# ============================================================================

# ⚠️ IMPORTANTE: Configure a API key no arquivo .env ou variável de ambiente
# Nunca commite a API key no código!
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

if not GEMINI_API_KEY:
    raise ValueError(
        "❌ GEMINI_API_KEY não configurada!\n"
        "Por favor, configure no arquivo .env:\n"
        "  GEMINI_API_KEY=sua_chave_aqui\n"
        "Ou defina a variável de ambiente GEMINI_API_KEY"
    )

GOOGLE_API_KEY = GEMINI_API_KEY  # Alias para compatibilidade

# Modelos Gemini
GEMINI_MODEL = "gemini-2.0-flash-exp"
GEMINI_PRO_MODEL = "gemini-2.0-flash-exp"
GEMINI_FLASH_MODEL = "gemini-2.0-flash-exp"

# ============================================================================
# EMBEDDINGS
# ============================================================================

EMBEDDINGS_MODEL = "sentence-transformers/paraphrase-multilingual-mpnet-base-v2"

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

MIN_CITATIONS_REQUIRED = 1
MAX_UNCITED_SENTENCES = 2
CITATION_VALIDATION_ENABLED = True
MIN_GROUNDING_SCORE = 0.6

# ============================================================================
# CHUNKING - Configurações de Divisão de Documentos
# ============================================================================

CHUNK_SIZE = 500
CHUNK_OVERLAP = 100

# ============================================================================
# RETRIEVAL - Configurações de Busca
# ============================================================================

TOP_K_DOCUMENTS = 2
SIMILARITY_THRESHOLD = 0.5

# ============================================================================
# CURADORIA AVANÇADA COM IA
# ============================================================================

ENABLE_ADVANCED_CURATION = True

# ============================================================================
# LIMITES DE VALIDAÇÃO DO PERFIL DO USUÁRIO ✅ ADICIONADO
# ============================================================================

# Idade
MINAGE = 14
MAXAGE = 120

# Peso (kg)
MINWEIGHT = 30
MAXWEIGHT = 300

# Altura (cm)
MINHEIGHT = 100
MAXHEIGHT = 250

# Calorias
MINCALORIES = 1000
MAXCALORIES = 5000

# ============================================================================
# VERSÃO DO APP
# ============================================================================

APP_VERSION = "4.3"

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
Desculpe, não encontrei informações suficientes nos documentos científicos disponíveis para responder sua pergunta com segurança.

📚 **Sugestões:**
- Reformule sua pergunta de forma mais específica
- Pergunte sobre tópicos relacionados a nutrição, alimentação saudável e saúde
- Verifique se há documentos relevantes sobre o tema na base de dados

Lembre-se: Eu só respondo com base em evidências científicas dos documentos carregados, garantindo informações seguras e confiáveis para você! 🔬✨
"""

# ============================================================================
# ONBOARDING - Questões para Perfil do Usuário ✅ ATUALIZADO
# ============================================================================

ONBOARDING_QUESTIONS = [
    {
        'key': 'nome',
        'question': '👤 Qual é o seu nome?',
        'type': 'text',
        'validation': lambda x: len(str(x).strip()) >= 2,
        'error_message': 'Por favor, insira um nome válido (mínimo 2 caracteres)'
    },
    {
        'key': 'idade',
        'question': '🎂 Qual é a sua idade?',
        'type': 'number',
        'min_value': MINAGE,  # ✅ Usa constante
        'max_value': MAXAGE,  # ✅ Usa constante
        'step': 1,
        'validation': lambda x: MINAGE <= x <= MAXAGE,
        'error_message': f'Por favor, insira uma idade entre {MINAGE} e {MAXAGE} anos'
    },
    {
        'key': 'genero',
        'question': '⚧️ Qual é o seu gênero?',
        'type': 'select',
        'options': ['Masculino', 'Feminino', 'Outro'],
        'validation': lambda x: x in ['Masculino', 'Feminino', 'Outro'],
        'error_message': 'Por favor, selecione uma opção'
    },
    {
        'key': 'peso',
        'question': '⚖️ Qual é o seu peso atual (em kg)?',
        'type': 'number',
        'min_value': float(MINWEIGHT),  # ✅ Usa constante
        'max_value': float(MAXWEIGHT),  # ✅ Usa constante
        'step': 0.1,
        'validation': lambda x: MINWEIGHT <= x <= MAXWEIGHT,
        'error_message': f'Por favor, insira um peso entre {MINWEIGHT} e {MAXWEIGHT} kg'
    },
    {
        'key': 'altura',
        'question': '📏 Qual é a sua altura (em cm)?',
        'type': 'number',
        'min_value': float(MINHEIGHT),  # ✅ Usa constante
        'max_value': float(MAXHEIGHT),  # ✅ Usa constante
        'step': 1.0,
        'validation': lambda x: MINHEIGHT <= x <= MAXHEIGHT,
        'error_message': f'Por favor, insira uma altura entre {MINHEIGHT} e {MAXHEIGHT} cm'
    },
    {
        'key': 'objetivo',
        'question': '🎯 Qual é o seu principal objetivo?',
        'type': 'select',
        'options': [
            'Perder peso de forma saudável',
            'Ganhar massa muscular',
            'Manter o peso atual',
            'Melhorar saúde geral',
            'Performance esportiva'
        ],
        'validation': lambda x: len(str(x)) > 0,
        'error_message': 'Por favor, selecione um objetivo'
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
            'Muito Intenso (atleta profissional)'
        ],
        'validation': lambda x: len(str(x)) > 0,
        'error_message': 'Por favor, selecione um nível de atividade'
    }
]

# ============================================================================
# VALIDAÇÃO DE USER PROFILE ✅ ATUALIZADO
# ============================================================================

VALIDATION_RULES = {
    'nome': {
        'type': str,
        'min_length': 2,
        'max_length': 100,
        'required': True
    },
    'idade': {
        'type': (int, float),
        'min_value': MINAGE,  # ✅ Usa constante
        'max_value': MAXAGE,  # ✅ Usa constante
        'required': True
    },
    'peso': {
        'type': (int, float),
        'min_value': MINWEIGHT,  # ✅ Usa constante
        'max_value': MAXWEIGHT,  # ✅ Usa constante
        'required': True
    },
    'altura': {
        'type': (int, float),
        'min_value': MINHEIGHT,  # ✅ Usa constante
        'max_value': MAXHEIGHT,  # ✅ Usa constante
        'required': True
    },
    'genero': {
        'type': str,
        'allowed_values': ['Masculino', 'Feminino', 'Outro'],
        'required': True
    },
    'objetivo': {
        'type': str,
        'min_length': 5,
        'required': True
    },
    'nivel_atividade': {
        'type': str,
        'min_length': 5,
        'required': True
    }
}

# ============================================================================
# LOGGING
# ============================================================================

LOG_LEVEL = "INFO"
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
LOG_FILE = str(BASE_DIR / LOGS_PATH / "nutriai.log")

# ============================================================================
# CURADORIA - Tipos e Níveis de Evidência
# ============================================================================

DOCUMENT_TYPES = [
    'guideline',
    'book',
    'article',
    'thesis',
    'manual',
    'review',
    'other'
]

EVIDENCE_LEVELS = ['A', 'B', 'C', 'D']

THEMATIC_AREAS = [
    'nutrição_geral',
    'nutrição_esportiva',
    'nutrição_clínica',
    'educação_alimentar_nutricional',
    'segurança_alimentar',
    'saúde_pública'
]

# ============================================================================
# HEALTH CALCULATOR - Multiplicadores de Atividade
# ============================================================================

ACTIVITY_MULTIPLIERS = {
    'Sedentário (pouco ou nenhum exercício)': 1.2,
    'Leve (exercício 1-3 dias/semana)': 1.375,
    'Moderado (exercício 3-5 dias/semana)': 1.55,
    'Intenso (exercício 6-7 dias/semana)': 1.725,
    'Muito Intenso (atleta profissional)': 1.9
}

# ============================================================================
# CACHE E PERFORMANCE
# ============================================================================

ENABLE_CACHE = True
CACHE_TTL = 3600  # 1 hora
MAX_CACHE_SIZE = 100

# ============================================================================
# INTERFACE - Streamlit
# ============================================================================

PAGE_TITLE = "NutriAI - Seu Assistente Nutricional Inteligente"
PAGE_ICON = "🥗"
LAYOUT = "wide"
INITIAL_SIDEBAR_STATE = "expanded"


# ============================================================================
# VALIDAÇÃO DO CONFIG
# ============================================================================

def validate_config():
    """Valida configurações essenciais"""
    issues = []
    
    # Validar API Key
    if not GEMINI_API_KEY or GEMINI_API_KEY == "":
        issues.append("GEMINI_API_KEY não configurada")
    
    # Validar paths
    if not Path(DOCUMENTS_PATH).exists():
        issues.append(f"Pasta de documentos não existe: {DOCUMENTS_PATH}")
    
    # Validar valores
    if CHUNK_SIZE <= 0:
        issues.append("CHUNK_SIZE deve ser positivo")
    
    if not (0 <= SIMILARITY_THRESHOLD <= 1):
        issues.append("SIMILARITY_THRESHOLD deve estar entre 0 e 1")
    
    # Validar limites
    if MINAGE >= MAXAGE:
        issues.append("MINAGE deve ser menor que MAXAGE")
    
    if MINWEIGHT >= MAXWEIGHT:
        issues.append("MINWEIGHT deve ser menor que MAXWEIGHT")
    
    if MINHEIGHT >= MAXHEIGHT:
        issues.append("MINHEIGHT deve ser menor que MAXHEIGHT")
    
    return issues


# ============================================================================
# TESTE
# ============================================================================

if __name__ == "__main__":
    print("=" * 80)
    print("CONFIGURAÇÕES DO NUTRIAI")
    print("=" * 80)
    
    print("\n📊 Constantes de Validação:")
    print(f"  Idade: {MINAGE} - {MAXAGE} anos")
    print(f"  Peso: {MINWEIGHT} - {MAXWEIGHT} kg")
    print(f"  Altura: {MINHEIGHT} - {MAXHEIGHT} cm")
    
    print("\n🔍 Validando configurações...")
    issues = validate_config()
    
    if issues:
        print("❌ Problemas encontrados:")
        for issue in issues:
            print(f"  - {issue}")
    else:
        print("✅ Todas as configurações estão OK!")
    
    print("\n" + "=" * 80)
