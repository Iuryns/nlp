# Passo 1: Curar Documentos

python scripts/auto_curate.py --mode ASSISTED --approved-by "Seu Nome"


# 2. Execute a reindexação
python reindex_documents.py --force

# Reinicie o Streamlit
streamlit run app.py
