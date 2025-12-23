# setup.py
"""
Script de setup automático - Curar e Indexar documentos
Uso: python setup.py
"""

import sys
import json
from pathlib import Path
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def get_curated_filenames():
    """Obtém lista de arquivos já curados"""
    try:
        import config
        metadata_file = Path(config.DOCUMENTS_METADATA_FILE)
        
        if not metadata_file.exists():
            return set()
        
        with open(metadata_file, 'r', encoding='utf-8') as f:
            metadata = json.load(f)
        
        return set(metadata.keys())
    except Exception as e:
        logger.error(f"Erro ao ler metadados: {e}")
        return set()


def main():
    """Setup completo automático"""
    print("=" * 80)
    print("🚀 NUTRIAI - SETUP AUTOMÁTICO")
    print("=" * 80)
    
    # 1. Importar módulos
    print("\n📦 Carregando módulos...")
    import config
    from advanced_curator import get_advanced_curator
    from document_manager import initialize_document_manager
    
    # 2. Verificar documentos
    print("\n📄 Verificando documentos...")
    doc_path = Path(config.DOCUMENTS_PATH)
    pdf_files = list(doc_path.glob("*.pdf"))
    
    if not pdf_files:
        print("❌ Nenhum PDF encontrado em documents/")
        sys.exit(1)
    
    print(f"✓ Encontrados {len(pdf_files)} PDFs")
    
    # 3. Curadoria
    print("\n🤖 Iniciando curadoria com IA...")
    adv_curator = get_advanced_curator()
    
    curated_files = get_curated_filenames()
    uncurated_files = [f for f in pdf_files if f.name not in curated_files]
    
    if uncurated_files:
        print(f"🤖 Curando {len(uncurated_files)} documentos...")
        
        for i, pdf_path in enumerate(uncurated_files, 1):
            print(f"  [{i}/{len(uncurated_files)}] {pdf_path.name}...")
            success = adv_curator.curate_document_with_ai(str(pdf_path))
            if not success:
                print(f"    ⚠️ Falha ao curar {pdf_path.name}")
        
        print(f"✅ Curadoria concluída!")
    else:
        print("✓ Todos os documentos já estão curados")
    
    # 4. Indexação
    print("\n💾 Indexando documentos...")
    
    # Deletar vectorstore antigo se existir
    vs_path = Path(config.VECTORSTORE_PATH)
    if vs_path.exists():
        import shutil
        try:
            shutil.rmtree(vs_path)
            print("✓ Vectorstore antigo removido")
        except Exception as e:
            print(f"⚠️ Não foi possível deletar vectorstore: {e}")
            print("   Por favor, feche o Streamlit e tente novamente")
            sys.exit(1)
    
    # Criar novo vectorstore
    doc_manager = initialize_document_manager()
    documents = doc_manager.load_documents_from_directory(
        str(doc_path),
        validate_curation=True
    )
    
    if documents:
        processed_docs = doc_manager.process_documents(documents)
        doc_manager.create_vectorstore(processed_docs)
        print(f"✅ {len(documents)} documentos indexados!")
    else:
        print("❌ Nenhum documento foi carregado")
        sys.exit(1)
    
    # 5. Concluído
    print("\n" + "=" * 80)
    print("✅ SETUP COMPLETO!")
    print("=" * 80)
    print("\n🚀 Agora você pode executar: streamlit run app.py")
    print()


if __name__ == "__main__":
    main()
