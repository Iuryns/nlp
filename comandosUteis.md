# Passo 1: Curar Documentos

python scripts/auto_curate.py --mode ASSISTED --approved-by "Seu Nome"


python document_curator.py --batch

# 2. Execute a reindexação
python reindex_documents.py --force

# Reinicie o Streamlit
streamlit run app.py

python reindex_documents.py --force --skip-validation


# Reindex normal (sem deletar vectorstore existente)

python reindex_documents.py

# Reindex forçado (deleta/renomeia vectorstore)

python reindex_documents.py --force

# Reindex rápido (sem validar PDFs)

python reindex_documents.py --force --skip-validation