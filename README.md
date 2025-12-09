# 🥗 NutriAI - Assistente Pessoal de Nutrição com IA

Sistema completo de assistente nutricional inteligente usando RAG (Retrieval-Augmented Generation), Gemini AI e Streamlit.

## ✨ Funcionalidades

### 🎯 Onboarding Personalizado
- Coleta de informações do usuário (nome, idade, peso, altura, objetivo)
- Interface interativa com barra de progresso
- Cálculo automático de métricas de saúde

### 📊 Cálculos Inteligentes
- **IMC** (Índice de Massa Corporal) com classificação
- **TMB** (Taxa Metabólica Basal)
- **Água diária** recomendada baseada em peso e atividade
- **Calorias objetivo** personalizadas por meta

### 💧 Sistema de Hidratação
- Rastreamento de consumo de água
- Barra de progresso visual em tempo real
- Lembretes para beber água
- Registro rápido (200ml, 300ml, 500ml)

### 🤖 Chat Inteligente com RAG
- Respostas baseadas em documentos científicos
- Busca híbrida (Local + Web quando necessário)
- Contexto personalizado do usuário
- Citação de fontes
- Tom encorajador e motivacional

### 📈 Dashboard Personalizado
- Métricas de saúde em tempo real
- Estatísticas de uso
- Dicas motivacionais diárias
- Perfil completo do usuário

---

## 🚀 Instalação

### Pré-requisitos

- Python 3.9 ou superior
- pip (gerenciador de pacotes Python)
- Conta Google AI (para chave API Gemini)

### Passo 1: Clonar o Repositório

git clone <seu-repositorio>
cd nutriai

text

### Passo 2: Criar Ambiente Virtual

**Windows (PowerShell):**
python -m venv venv
.\venv\Scripts\Activate.ps1

text

**Windows (CMD):**
python -m venv venv
venv\Scripts\activate.bat

text

**Linux/Mac:**
python3 -m venv venv
source venv/bin/activate

text

### Passo 3: Instalar Dependências

pip install -r requirements.txt

text

### Passo 4: Configurar API Key

1. Acesse [Google AI Studio](https://aistudio.google.com/app/apikey)
2. Crie uma API Key do Gemini
3. Crie um arquivo `.env` na raiz do projeto:

GEMINI_API_KEY=sua_chave_api_aqui
DOCUMENTS_PATH=./documents
VECTORSTORE_PATH=./vectorstore
USER_PROFILE_PATH=./user_profile.json

text

### Passo 5: Adicionar Documentos

Coloque seus documentos de nutrição (PDF ou TXT) na pasta `documents/`:

nutriai/
├── documents/
│ ├── guia_alimentar.pdf
│ ├── nutrition_guide.txt
│ └── ...outros documentos

text

### Passo 6: Executar o App

streamlit run app.py

text

O navegador abrirá automaticamente em `http://localhost:8501`

---

## 📁 Estrutura do Projeto

nutriai/
├── app.py # Interface principal Streamlit
├── config.py # Configurações globais
├── document_manager.py # Gerenciamento de documentos
├── rag_chain.py # Sistema RAG inteligente
├── user_profile.py # Gerenciamento de perfil
├── health_calculator.py # Calculadora de métricas
├── embeddings_manager.py # Gerenciador de embeddings
├── test_rag_system.py # Testes de qualidade
├── requirements.txt # Dependências Python
├── .env # Variáveis de ambiente (criar)
├── .gitignore # Arquivos ignorados pelo git
├── README.md # Este arquivo
│
├── documents/ # Documentos para RAG (criar)
│ └── (seus PDFs e TXTs aqui)
│
├── vectorstore/ # Base vetorial (gerado automaticamente)
├── user_profile.json # Perfil do usuário (gerado automaticamente)
└── venv/ # Ambiente virtual Python

text

---

## 🎮 Como Usar

### Primeira Execução - Onboarding

1. **Execute o app**: `streamlit run app.py`
2. **Aguarde**: O sistema irá indexar automaticamente os documentos da pasta `documents/` (pode levar alguns minutos na primeira vez)
3. **Responda as perguntas**:
   - Nome
   - Idade
   - Gênero
   - Peso (kg)
   - Altura (cm)
   - Objetivo
   - Nível de atividade física

4. **Métricas calculadas**: IMC, água diária, TMB, calorias objetivo

### Usando o Chat

**Perguntas que você pode fazer:**

- "O que é uma alimentação saudável?"
- "Como posso perder peso de forma saudável?"
- "Quais alimentos devo evitar?"
- "Como calcular minhas calorias?"
- "O que são alimentos ultraprocessados?"
- "Qual a importância das proteínas?"
- "Como montar um prato balanceado?"

### Registrando Água

No dashboard lateral, clique nos botões:
- **💧 200ml** - Um copo pequeno
- **🥤 300ml** - Um copo médio
- **🚰 500ml** - Uma garrafa pequena

### Dashboard

- **Métricas**: IMC, TMB, progresso de água
- **Estatísticas**: Total de interações
- **Dica do Dia**: Mensagem motivacional personalizada
- **Controles**: Ver perfil, limpar chat, reconfigurar

---

## ⚙️ Configuração Avançada

### Personalizar Prompts

Edite `config.py` para alterar:
- **SYSTEM_PROMPT**: Personalidade do assistente
- **TEMPERATURE**: Criatividade das respostas (0.0-1.0)
- **MAX_TOKENS**: Tamanho máximo das respostas
- **TOP_K_RESULTS**: Quantidade de documentos recuperados

### Adicionar Mais Perguntas no Onboarding

Edite `ONBOARDING_QUESTIONS` em `config.py`:

{
"key": "nova_pergunta",
"question": "Sua pergunta aqui?",
"type": "text", # ou "number", "select"
"validation": lambda x: len(x) > 0
}

text

### Customizar Cálculos

Edite `health_calculator.py` para ajustar fórmulas:
- IMC
- Água diária
- TMB
- Calorias

---

## 🧪 Testes de Qualidade

Execute os testes automatizados:

python test_rag_system.py

text

**O que é testado:**
- Configurações
- Carregamento de documentos
- Indexação no vector store
- Qualidade de retrieval
- Relevância das respostas
- Fidelidade aos documentos
- Completude das respostas
- Citação de fontes

**Relatório JSON** será gerado com todas as métricas.

---

## 🐛 Troubleshooting

### Erro: "GEMINI_API_KEY não configurada"
**Solução**: Crie arquivo `.env` com sua chave API

### Erro: "Nenhum documento encontrado"
**Solução**: Adicione arquivos PDF ou TXT na pasta `documents/`

### Erro: "Cannot copy out of meta tensor"
**Solução**: O `embeddings_manager.py` resolve isso. Certifique-se de que está usando a versão atualizada.

### App muito lento na primeira execução
**Normal**: A indexação inicial dos documentos pode levar 2-5 minutos dependendo da quantidade de arquivos.

### Respostas genéricas
**Solução**: 
1. Verifique se documentos foram indexados
2. Execute `python test_rag_system.py` para diagnosticar
3. Adicione mais documentos relevantes

---

## 📊 Métricas de Saúde

### IMC (Índice de Massa Corporal)
- **< 18.5**: Abaixo do peso
- **18.5 - 24.9**: Peso normal
- **25.0 - 29.9**: Sobrepeso
- **30.0 - 34.9**: Obesidade grau I
- **35.0 - 39.9**: Obesidade grau II
- **≥ 40.0**: Obesidade grau III

### TMB (Taxa Metabólica Basal)
Calorias que seu corpo queima em repouso.

**Fórmula de Harris-Benedict:**
- **Homens**: 88.362 + (13.397 × peso) + (4.799 × altura) - (5.677 × idade)
- **Mulheres**: 447.593 + (9.247 × peso) + (3.098 × altura) - (4.330 × idade)

### Água Diária
**Fórmula base**: 35ml × peso (kg)

**Ajustes por atividade:**
- Sedentário: ×1.0
- Leve: ×1.1
- Moderado: ×1.2
- Intenso: ×1.3

---

## 🎨 Customização Visual

O app usa CSS customizado em `app.py`. Para alterar cores:

/* Cor principal */
#00d4ff → Sua cor

/* Gradientes */
linear-gradient(135deg, #00d4ff 0%, #0099ff 100%)

text

---

## 🔐 Segurança

- ✅ API Keys em variáveis de ambiente (`.env`)
- ✅ Dados do usuário armazenados localmente
- ✅ Sem compartilhamento de dados
- ✅ Vector store local (sem upload para nuvem)

**Importante**: Nunca compartilhe seu arquivo `.env` ou API key!

---

## 📝 Licença

Este projeto é de código aberto para fins educacionais.

---

## 🤝 Contribuindo

Contribuições são bem-vindas! Para contribuir:

1. Fork o projeto
2. Crie uma branch (`git checkout -b feature/nova-funcionalidade`)
3. Commit suas mudanças (`git commit -m 'Adiciona nova funcionalidade'`)
4. Push para a branch (`git push origin feature/nova-funcionalidade`)
5. Abra um Pull Request

---

## 📞 Suporte

Dúvidas ou problemas? Abra uma issue no GitHub!

---

## 🙏 Agradecimentos

- **Google Gemini AI**: Modelo de linguagem
- **LangChain**: Framework RAG
- **Streamlit**: Interface web
- **ChromaDB**: Vector store
- **Ministério da Saúde**: Guia Alimentar para População Brasileira

---

## 🎯 Roadmap

### Próximas Funcionalidades
- [ ] Gráficos de progresso semanal/mensal
- [ ] Planejamento de refeições personalizado
- [ ] Lista de compras automática
- [ ] Lembretes push de hidratação
- [ ] Exportar relatórios em PDF
- [ ] Integração com apps de fitness
- [ ] Modo offline para consultas básicas
- [ ] Suporte a mais idiomas

---

**Desenvolvido com 💚 para ajudar você a ter uma vida mais saudável!**
📁 Criar: .gitignore
text
# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
venv/
env/
ENV/

# Streamlit
.streamlit/

# Vector Store
vectorstore/

# User Data
user_profile.json

# Environment Variables
.env
.env.local

# IDE
.vscode/
.idea/
*.swp
*.swo

# OS
.DS_Store
Thumbs.db

# Logs
*.log

# Test Reports
rag_quality_report_*.json

# Temporary files
*.tmp
*.bak
🎯 Checklist Final de Instalação
Crie estes arquivos no seu projeto:

text
✅ app.py (atualizado acima)
✅ config.py (atualizado acima)
✅ document_manager.py (atualizado acima)
✅ rag_chain.py (já existe)
✅ user_profile.py (novo)
✅ health_calculator.py (novo)
✅ embeddings_manager.py (novo)
✅ requirements.txt (atualizado acima)
✅ README.md (novo)
✅ .gitignore (novo)
✅ .env (criar com sua API key)

📁 Criar pastas:
✅ documents/ (adicionar seus PDFs)
🚀 Comando de Instalação Rápida
Execute isso no terminal (com ambiente virtual ativado):

bash
# Instalar dependências
pip install -r requirements.txt

# Criar estrutura de pastas
mkdir documents vectorstore

# Copiar arquivo de exemplo
echo "GEMINI_API_KEY=sua_chave_aqui" > .env

# Executar app
streamlit run app.py