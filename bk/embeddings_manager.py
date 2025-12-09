# embeddings_manager.py
"""
Gerenciador Singleton de Embeddings para evitar múltiplas inicializações
"""
import logging
from langchain_community.embeddings import HuggingFaceEmbeddings

logger = logging.getLogger(__name__)


class EmbeddingsManager:
    """Singleton para gerenciar uma única instância de embeddings"""
    _instance = None
    _embeddings = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(EmbeddingsManager, cls).__new__(cls)
        return cls._instance
    
    def get_embeddings(self):
        """Retorna a instância única de embeddings"""
        if self._embeddings is None:
            try:
                logger.info("Inicializando embeddings...")
                self._embeddings = HuggingFaceEmbeddings(
                    model_name="sentence-transformers/all-MiniLM-L6-v2",
                    model_kwargs={'device': 'cpu'},
                    encode_kwargs={'normalize_embeddings': True}
                )
                logger.info("✓ Embeddings inicializados")
            except Exception as e:
                logger.error(f"Erro ao inicializar embeddings: {e}")
                raise
        
        return self._embeddings
    
    def reset(self):
        """Reseta a instância"""
        self._embeddings = None


def get_embeddings():
    """Função helper para obter embeddings"""
    manager = EmbeddingsManager()
    return manager.get_embeddings()
