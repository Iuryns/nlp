# 🥗 NutriAI - Assistente de Educação Nutricional com RAG Grounded-Only

<div align="center">

![NutriAI](https://img.shields.io/badge/NutriAI-v4.0-success?style=for-the-badge&logo=streamlit)
![Python](https://img.shields.io/badge/Python-3.10+-blue?style=for-the-badge&logo=python)
![Gemini](https://img.shields.io/badge/Gemini-2.5--Flash-orange?style=for-the-badge&logo=google)
![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)

**Assistente Inteligente de Nutrição Baseado em Evidências Científicas**

Sistema RAG (Retrieval-Augmented Generation) com validação de citações e interface premium

[🚀 Começar](#-instalação) • [📖 Documentação](#-como-funciona) • [🎯 Funcionalidades](#-funcionalidades-principais) • [🏗️ Arquitetura](#️-arquitetura-do-sistema)

</div>

---

## 📋 Sobre o Projeto

O **NutriAI** é um assistente de educação nutricional desenvolvido para TCC, utilizando tecnologias de ponta em IA e RAG (Retrieval-Augmented Generation). O sistema opera em modo **Grounded-Only**, garantindo que todas as respostas sejam fundamentadas exclusivamente em documentos científicos curados.

### 🎯 Diferenciais

- ✅ **100% Baseado em Evidências**: Todas as respostas são ancoradas em documentos científicos validados
- ✅ **Validação de Citações**: Sistema automático de verificação de grounding e cobertura de citações
- ✅ **Abstenção Inteligente**: O sistema se abstém de responder quando não há evidência suficiente
- ✅ **Interface Premium**: Design moderno com animações e responsividade total
- ✅ **Rastreabilidade Total**: Logging completo de todas as interações com metadados
- ✅ **Personalização**: Perfil do usuário com cálculos de saúde (IMC, TMB, GET)

---

## 🚀 Funcionalidades Principais

### 🎓 Sistema RAG Grounded-Only

- **Recuperação Inteligente**: Busca semântica com Chroma + Sentence-Transformers
- **Avaliação Multi-Critério**: 5 critérios de aprovação baseados em similaridade e evidência
- **Geração Controlada**: Respostas geradas exclusivamente com base no contexto recuperado
- **Validação Automática**: CitationValidator verifica integridade das citações

### 💬 Interface de Chat Avançada

- **Design Moderno**: Glassmorphism, gradientes e animações suaves
- **Modo Dark/Light**: Adaptação automática ao tema do sistema
- **Fontes Expandíveis**: Exibição detalhada das fontes científicas consultadas
- **Badges de Status**: Indicadores visuais de validação e tipo de resposta

### 📊 Dashboard Personalizado

- **Perfil do Usuário**: Nome, idade, peso, altura, objetivo
- **Métricas de Saúde**: IMC, TMB, GET calculados automaticamente
- **Gestão de Corpus**: Visualização dos documentos científicos disponíveis
- **Estatísticas**: Métricas de validação e confiança das respostas

### 🔍 Sistema de Curadoria

- **Validação de Documentos**: Apenas documentos aprovados entram no corpus
- **Níveis de Evidência**: Classificação A, B, C, D baseada em critérios científicos
- **Metadados Ricos**: Título, autor, ano, área temática, tipo de fonte
- **Gestão via Script**: Interface CLI para aprovar/reprovar documentos

---

## 🛠️ Instalação

### Pré-requisitos

- **Python 3.10+** (recomendado 3.11)
- **Pip** atualizado
- **Chave API do Google Gemini** ([Obter aqui](https://ai.google.dev/))
- **Git** (opcional, para clonar)
- **8GB RAM** mínimo (recomendado 16GB)
- **5GB espaço em disco** (para modelos de embeddings)

### Passo a Passo

#### 1️⃣ Clonar o Repositório

git clone https://github.com/seu-usuario/nutri-ai-tcc.git
cd nutri-ai-tcc

text

#### 2️⃣ Criar Ambiente Virtual

**Windows:**
python -m venv venv
venv\Scripts\activate

text

**Linux/macOS:**
python3 -m venv venv
source venv/bin/activate

text

#### 3️⃣ Instalar Dependências

Atualizar pip
pip install --upgrade pip

Instalar requirements
pip install -r requirements.txt

text

**Dependências Principais:**
- `streamlit` - Framework web
- `google-generativeai` - API do Gemini
- `langchain-community` - Vector store (Chroma)
- `sentence-transformers` - Embeddings multilíngues
- `pypdf` - Leitura de PDFs
- `python-dotenv` - Variáveis de ambiente

#### 4️⃣ Configurar Variáveis de Ambiente

Crie um arquivo `.env` na raiz do projeto:

============================================
CONFIGURAÇÃO DA API GEMINI
============================================
GEMINI_API_KEY=sua_chave_aqui
GOOGLE_API_KEY=sua_chave_aqui

============================================
CAMINHOS
============================================
VECTORSTORE_PATH=./vectorstore
DOCUMENTS_PATH=./documents

============================================
MODELO E PARÂMETROS
============================================
MODEL_NAME=gemini-2.5-flash
TEMPERATURE=0.3
MAX_TOKENS=2048

============================================
RAG OTIMIZADO
============================================
CHUNK_SIZE=1000
CHUNK_OVERLAP=200
TOP_K_RESULTS=8
SIMILARITY_THRESHOLD=0.22
ABSTENTION_THRESHOLD=0.30
MIN_EVIDENCE_SCORE=0.4

text

> ⚠️ **IMPORTANTE**: Adicione `.env` ao `.gitignore` para não vazar sua chave de API!

#### 5️⃣ Preparar Base Científica

Criar pasta de documentos (se não existir)
mkdir documents

Copiar seus PDFs científicos para a pasta documents/
Exemplos: guias oficiais, livros de nutrição, artigos revisados
Estrutura sugerida:
documents/
├── guia_alimentar_2014.pdf
├── krause_alimentos_nutricao.pdf
├── ebook_nutricao_esportiva.pdf
└── ...

text

#### 6️⃣ Curadoria de Documentos

Executar interface de curadoria
python scripts/curate_documents.py

O script irá:
1. Listar todos os PDFs em documents/
2. Solicitar metadados para cada um:
- Título
- Autor/Autoridade
- Ano de publicação
- Nível de evidência (A/B/C/D)
- Área temática
- Tipo de fonte
3. Salvar aprovações em curator_metadata.json
text

**Critérios de Aprovação Automática:**
- ✅ Nível de evidência A ou B
- ✅ Ano de publicação ≥ 2015
- ✅ Fonte primária ou livro/guia

#### 7️⃣ Indexar Documentos

Gerar vector store (primeira vez ou após adicionar documentos)
python reindex_documents.py

Forçar reindexação completa
python reindex_documents.py --force

O processo:
1. Lê todos os PDFs aprovados
2. Segmenta em chunks de 1000 caracteres
3. Gera embeddings com modelo multilíngue
4. Cria/atualiza banco vetorial Chroma
5. Tempo estimado: 2-5 min para 10 documentos
text

#### 8️⃣ Executar a Aplicação

streamlit run app.py

text

**Saída esperada:**
You can now view your Streamlit app in your browser.

Local URL: http://localhost:8501
Network URL: http://192.168.1.49:8501

text

Abra o navegador e acesse `http://localhost:8501` 🎉

---

## 📂 Estrutura do Projeto

nutri-ai-tcc/
│
├── 📄 app.py # Interface Streamlit principal
├── 📄 rag_chain.py # Cadeia RAG Grounded-Only
├── 📄 document_manager.py # Gestão de documentos e chunking
├── 📄 embeddings_manager.py # Gerenciador de embeddings (singleton)
├── 📄 user_profile.py # Perfil e estado do usuário
├── 📄 health_calculator.py # Cálculos de IMC, TMB, GET, macros
├── 📄 logger_system.py # Sistema de logging estruturado
├── 📄 document_curator.py # Sistema de curadoria de documentos
├── 📄 citation_validator.py # Validador de citações científicas
├── 📄 config.py # Configurações e hiperparâmetros
├── 📄 reindex_documents.py # Script de reindexação
├── 📄 requirements.txt # Dependências Python
├── 📄 .env # Variáveis de ambiente (NÃO VERSIONAR)
├── 📄 .gitignore # Arquivos ignorados pelo Git
├── 📄 README.md # Este arquivo
│
├── 📁 scripts/ # Scripts auxiliares
│ ├── curate_documents.py # Interface de curadoria CLI
│ ├── analyze_logs.py # Análise de logs de interações
│ └── export_corpus.py # Exportar resumo do corpus
│
├── 📁 documents/ # PDFs científicos (ADICIONAR MANUALMENTE)
│ ├── guia_alimentar_2014.pdf
│ ├── krause_alimentos.pdf
│ └── ...
│
├── 📁 vectorstore/ # Banco vetorial Chroma (GERADO)
│ └── chroma.sqlite3
│
├── 📁 logs/ # Logs de interações (GERADO)
│ └── conversation_2025-12-12.jsonl
│
└── 📁 data/ # Dados auxiliares
├── curator_metadata.json # Metadados de curadoria
└── user_profile.json # Perfil do usuário

text

---

## 🧠 Como Funciona

### 🔄 Fluxo de uma Pergunta

graph TD
A[Usuário faz pergunta] --> B[Gerar embeddings da query]
B --> C[Buscar no Chroma top-8 docs]
C --> D{Avaliar Qualidade}

text
D -->|Confiança ≥ 30%| E[Gerar resposta com Gemini]
D -->|Confiança < 30%| F[Abstenção controlada]

E --> G[Validar citações]
G --> H[Exibir resposta + fontes]

F --> I[Exibir resumo do corpus]

H --> J[Registrar no log]
I --> J
text

### 📊 Avaliação Multi-Critério

O sistema usa **5 critérios** para decidir se responde ou se abstém:

| Critério | Condição | Peso |
|----------|----------|------|
| 1. Confidence Total | `conf ≥ 0.30` | 40% sim + 60% evid |
| 2. Alta Evidência | `evid ≥ 0.70` + `sim ≥ 0.20` | Prioriza qualidade |
| 3. Boa Similaridade | `sim ≥ 0.35` + `evid ≥ 0.40` | Balanceado |
| 4. Múltiplas Fontes | `docs ≥ 3` + `evid ≥ 0.50` | Consenso |
| 5. Doc Único Relevante | `docs ≥ 1` + `sim ≥ 0.45` | Match exato |

**Se nenhum critério for atendido → Abstenção**

### 🎯 Níveis de Evidência

| Nível | Descrição | Score | Exemplo |
|-------|-----------|-------|---------|
| **A** | Revisão sistemática, meta-análise | 1.0 | Cochrane Review |
| **B** | Estudos controlados, guidelines oficiais | 0.8 | Guia Alimentar MS |
| **C** | Estudos observacionais, livros acadêmicos | 0.6 | Krause - Alimentos |
| **D** | Opinião de especialistas, receitas | 0.4 | E-books práticos |

### 🔍 Validação de Citações

Após gerar a resposta, o sistema valida:

1. **Citation Coverage**: % de chunks citados
2. **Grounding Score**: Precisão das citações
3. **Hallucination Detection**: Identifica citações inexistentes
4. **Missing Citations**: Detecta trechos sem fundamentação

**Resultado:**
- ✅ **Válido**: Score ≥ 0.7 e Coverage ≥ 0.8
- ⚠️ **Com Ressalvas**: Score < 0.7 ou Coverage < 0.8

---

## 🎨 Interface Premium

### Características Visuais

- **Gradientes Animados**: Header com shimmer effect
- **Glassmorphism**: Cards com blur e transparência
- **Micro-interações**: Hover effects, scale, transitions
- **Animações Suaves**: Slide, fade, expand com easing
- **Dark/Light Automático**: Baseado no tema do sistema
- **Responsividade Total**: Mobile-first design

### Componentes

| Componente | Descrição |
|------------|-----------|
| **Hero Header** | Título animado com gradiente e badges |
| **Chat Cards** | Mensagens flutuantes com border gradiente |
| **Expanders** | Fontes científicas com animação de expansão |
| **Status Badges** | Indicadores coloridos de validação |
| **Input Moderno** | Border radius 50px com focus effect |
| **Scrollbar Custom** | Gradiente e animação smooth |

---

## 🧪 Testes e Validação

### Teste Básico de Funcionamento

1. Verificar se o ambiente está ativo
pip list | grep streamlit

2. Testar imports
python -c "import streamlit; import google.generativeai; print('OK')"

3. Verificar vector store
python -c "from pathlib import Path; print(Path('vectorstore').exists())"

4. Rodar app em modo debug
streamlit run app.py --server.headless true

text

### Perguntas de Teste Recomendadas

1. **Teste de Recuperação Básica**
   - "Quais são os benefícios de uma alimentação saudável?"
   - ✅ Deve retornar resposta com fontes

2. **Teste de Match Específico**
   - "Quero uma receita de bolo de banana com aveia"
   - ✅ Deve encontrar documento específico se existir

3. **Teste de Abstenção**
   - "Como fazer cirurgia bariátrica?"
   - 🚫 Deve abster-se (fora do escopo nutricional básico)

4. **Teste de Validação**
   - Verificar se badges de validação aparecem
   - Conferir se fontes listadas correspondem ao conteúdo

### Métricas de Qualidade

Analise os logs para verificar:

Ver últimas interações
python scripts/analyze_logs.py --last 10

Estatísticas gerais
python scripts/analyze_logs.py --stats

text

**Métricas esperadas:**
- Taxa de abstenção: 10-20% (depende do corpus)
- Confiança média: ≥ 0.50
- Cobertura de citações: ≥ 0.70

---

## 📊 Análise de Logs

Os logs ficam em `logs/conversation_YYYY-MM-DD.jsonl` com estrutura:

{
"interaction_id": "20251212_123456_789012",
"timestamp": "2025-12-12T12:34:56.789012",
"user_query": "Pergunta do usuário",
"bot_response": "Resposta completa",
"metadata": {
"fontes": [...],
"confianca": 0.65,
"tipo_busca": "grounded",
"grounding_score": 0.78,
"validation": {...}
}
}

text

### Scripts de Análise

Estatísticas gerais
python scripts/analyze_logs.py

Exportar para CSV
python scripts/analyze_logs.py --export report.csv

Filtrar por confiança
python scripts/analyze_logs.py --min-confidence 0.7

text

---

## 🔧 Configuração Avançada

### Ajustar Thresholds

Edite `config.py`:

Mais permissivo (mais respostas, menos abstenções)
SIMILARITY_THRESHOLD = 0.20 # padrão: 0.22
ABSTENTION_THRESHOLD = 0.25 # padrão: 0.30
MIN_EVIDENCE_SCORE = 0.3 # padrão: 0.4

Mais rigoroso (menos respostas, mais abstenções)
SIMILARITY_THRESHOLD = 0.30
ABSTENTION_THRESHOLD = 0.40
MIN_EVIDENCE_SCORE = 0.6

text

Após modificar, **reindexar**:
python reindex_documents.py --force

text

### Trocar Modelo de Embeddings

Em `embeddings_manager.py`:

Modelo atual (recomendado para português)
MODEL_NAME = "sentence-transformers/paraphrase-multilingual-mpnet-base-v2"

Alternativas:
- "sentence-transformers/paraphrase-MiniLM-L6-v2" (mais rápido, inglês)
- "neuralmind/bert-base-portuguese-cased" (português BR)
text

### Ajustar Chunk Size

Em `config.py`:

Chunks maiores = mais contexto, mas menos precisão
CHUNK_SIZE = 1500
CHUNK_OVERLAP = 300

Chunks menores = mais precisão, mas menos contexto
CHUNK_SIZE = 800
CHUNK_OVERLAP = 150

text

---

## 🚀 Deployment

### Opção 1: Streamlit Community Cloud

1. Suba o código no GitHub
2. Acesse [share.streamlit.io](https://share.streamlit.io)
3. Conecte seu repositório
4. Configure secrets (`.env` via interface web)
5. Deploy automático!

**Limitações:**
- 1GB RAM (pode ser pouco para modelos grandes)
- Timeout de 10 min para carregamento

### Opção 2: Railway / Render

Adicionar arquivo railway.toml ou render.yaml
Configurar variáveis de ambiente
Push para deploy automático
text

### Opção 3: Docker (Local/Server)

FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8501

CMD ["streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0"]

text
undefined
docker build -t nutri-ai .
docker run -p 8501:8501 --env-file .env nutri-ai

text

---

## 🤝 Contribuindo

Contribuições são bem-vindas! Por favor:

1. Fork o projeto
2. Crie uma branch para sua feature (`git checkout -b feature/MinhaFeature`)
3. Commit suas mudanças (`git commit -m 'Add: MinhaFeature'`)
4. Push para a branch (`git push origin feature/MinhaFeature`)
5. Abra um Pull Request

### Guia de Estilo

- **Python**: PEP 8 + type hints
- **Commits**: Conventional Commits (feat:, fix:, docs:, etc.)
- **Documentação**: Docstrings em português

---

## 📝 Roadmap

- [ ] Suporte a múltiplos idiomas
- [ ] Integração com Telegram/WhatsApp
- [ ] Sistema de feedback do usuário
- [ ] Geração de relatórios PDF personalizados
- [ ] API REST para integração
- [ ] Dashboard de analytics avançado
- [ ] Modo de comparação de dietas
- [ ] Integração com apps de fitness (MyFitnessPal, etc.)

---

## 📄 Licença

Este projeto está sob a licença MIT. Veja o arquivo [LICENSE](LICENSE) para mais detalhes.

---

## 🙏 Agradecimentos

- [Streamlit](https://streamlit.io/) - Framework web incrível
- [Google Gemini](https://ai.google.dev/) - LLM poderoso e acessível
- [LangChain](https://www.langchain.com/) - Ferramentas para RAG
- [Sentence-Transformers](https://www.sbert.net/) - Embeddings de qualidade
- [Chroma](https://www.trychroma.com/) - Vector database simples e eficaz

---

## 📬 Contato

**Desenvolvido por:** Iury Neres Santana  
**Email:** iurysantana123@gmail.com
**LinkedIn:** [linkedin.com/in/seu-perfil](https://www.linkedin.com/in/iuryns/)  
**GitHub:** [@Iuryns](https://github.com/Iuryns)

---

## ⭐ Se este projeto te ajudou, deixe uma estrela!

<div align="center">

**NutriAI v4.0** - Educação Nutricional Baseada em Evidências 🥗

Made with ❤️ and 🤖 for TCC...

</div>