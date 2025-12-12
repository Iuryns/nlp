# reindex_documents.py
"""
Script de Reindexação de Documentos Curados
Versão TCC: 3.0
"""

import sys
import logging
from pathlib import Path

import config
from document_manager import initialize_document_manager
from document_curator import get_document_curator

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def reindex_curated_documents(force: bool = False) -> bool:
    """
    Reindexar APENAS documentos curados
    
    Args:
        force: Se True, deleta vector store existente
    
    Returns:
        True se bem-sucedido
    """
    try:
        logger.info("=" * 80)
        logger.info("🔄 REINDEXAÇÃO DE DOCUMENTOS CURADOS")
        logger.info("=" * 80)
        
        # 1. Verificar curadoria
        curator = get_document_curator()
        approved_files = curator.get_approved_files()
        
        if not approved_files:
            logger.error("❌ Nenhum documento na lista de curadoria!")
            logger.info("💡 Execute primeiro: python -m scripts.curate_documents")
            return False
        
        logger.info(f"📋 {len(approved_files)} documentos aprovados para indexação")
        
        # 2. Inicializar gerenciador
        manager = initialize_document_manager()
        
        # 3. Deletar vector store se force=True
        if force:
            logger.info("🗑️ Deletando vector store existente...")
            manager.delete_vectorstore()
        
        # 4. Carregar documentos curados
        doc_path = Path(config.DOCUMENTS_PATH)
        if not doc_path.exists():
            logger.error(f"❌ Diretório não encontrado: {doc_path}")
            return False
        
        logger.info(f"📂 Carregando documentos de: {doc_path}")
        
        documents = manager.load_documents_from_directory(
            str(doc_path),
            validate_curation=True  # Validação obrigatória
        )
        
        if not documents:
            logger.error("❌ Nenhum documento curado carregado!")
            logger.info("Verifique se os arquivos PDF estão na pasta documents/")
            logger.info("E se os nomes correspondem aos da lista de curadoria")
            return False
        
        logger.info(f"✓ {len(documents)} documentos carregados")
        
        # 5. Processar documentos
        logger.info("⚙️ Processando documentos em chunks...")
        processed_docs = manager.process_documents(documents)
        
        if not processed_docs:
            logger.error("❌ Nenhum chunk criado!")
            return False
        
        logger.info(f"✓ {len(processed_docs)} chunks criados")
        
        # 6. Criar vector store
        logger.info("💾 Criando vector store...")
        manager.create_vectorstore(processed_docs)
        
        # 7. Verificar resultado
        stats = manager.get_document_stats()
        logger.info("=" * 80)
        logger.info("✅ REINDEXAÇÃO CONCLUÍDA COM SUCESSO!")
        logger.info("=" * 80)
        logger.info(f"📊 Estatísticas:")
        logger.info(f"   • Documentos curados: {len(approved_files)}")
        logger.info(f"   • Documentos carregados: {len(documents)}")
        logger.info(f"   • Chunks indexados: {stats['total_chunks']}")
        logger.info(f"   • Vector store: {stats['vectorstore_path']}")
        logger.info("=" * 80)
        
        return True
    
    except Exception as e:
        logger.error(f"❌ Erro durante reindexação: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Reindexar documentos curados")
    parser.add_argument(
        '--force',
        action='store_true',
        help='Forçar reindexação (deleta vector store existente)'
    )
    
    args = parser.parse_args()
    
    success = reindex_curated_documents(force=args.force)
    
    sys.exit(0 if success else 1)
