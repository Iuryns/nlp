# embeddings_manager.py
"""
Gerenciador de Embeddings com Singleton
Wrapper compatível com LangChain para SentenceTransformer
Versão: 2.0
"""
import logging
from typing import List
from sentence_transformers import SentenceTransformer
from langchain_core.embeddings import Embeddings

logger = logging.getLogger(__name__)

# 🔥 SINGLETON GLOBAL
_embeddings_instance = None


class SentenceTransformerEmbeddings(Embeddings):
    """
    Wrapper para SentenceTransformer compatível com LangChain
    Implementa a interface Embeddings necessária para Chroma
    """
    
    def __init__(self, model_name: str = "neuralmind/bert-base-portuguese-cased"):
        """
        Inicializa o modelo de embeddings
        
        Args:
            model_name: Nome do modelo do HuggingFace
        """
        self.model_name = model_name
        self.model = None
        self._load_model()
    
    def _load_model(self):
        """Carrega o modelo SentenceTransformer"""
        try:
            logger.info(f"🔄 Carregando modelo: {self.model_name}")
            self.model = SentenceTransformer(self.model_name)
            logger.info(f"✓ Modelo carregado com sucesso")
        except Exception as e:
            logger.error(f"❌ Erro ao carregar {self.model_name}: {e}")
            # Fallback para modelo mais leve
            logger.info("🔄 Usando fallback: all-MiniLM-L6-v2")
            self.model_name = "all-MiniLM-L6-v2"
            self.model = SentenceTransformer(self.model_name)
    
    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        """
        Gera embeddings para múltiplos documentos
        Interface requerida pelo LangChain
        
        Args:
            texts: Lista de textos para gerar embeddings
            
        Returns:
            Lista de vetores de embeddings
        """
        if not texts:
            return []
        
        try:
            # SentenceTransformer.encode retorna numpy array
            embeddings = self.model.encode(texts, show_progress_bar=False)
            # Converter para lista de listas
            return embeddings.tolist()
        except Exception as e:
            logger.error(f"❌ Erro ao gerar embeddings de documentos: {e}")
            raise
    
    def embed_query(self, text: str) -> List[float]:
        """
        Gera embedding para uma query única
        Interface requerida pelo LangChain
        
        Args:
            text: Texto da query
            
        Returns:
            Vetor de embedding
        """
        try:
            # SentenceTransformer.encode aceita string única
            embedding = self.model.encode(text, show_progress_bar=False)
            # Converter para lista
            return embedding.tolist()
        except Exception as e:
            logger.error(f"❌ Erro ao gerar embedding de query: {e}")
            raise


def get_embeddings(force_reload: bool = False) -> SentenceTransformerEmbeddings:
    """
    Retorna instância singleton de embeddings
    
    Args:
        force_reload: Se True, força recarregar o modelo
        
    Returns:
        Instância de SentenceTransformerEmbeddings
    """
    global _embeddings_instance
    
    if _embeddings_instance is None or force_reload:
        logger.info("🚀 Inicializando embeddings manager (singleton)")
        
        # 🎯 ESCOLHA DO MODELO
        # Opção 1: Multilingual de alta qualidade (RECOMENDADO)
        model_name = "sentence-transformers/paraphrase-multilingual-mpnet-base-v2"
        
        # Opção 2: Português específico (se preferir)
        # model_name = "rufimelo/Legal-BERTimbau-sts-base-ma-v3"
        
        # Opção 3: Multilingual menor (mais rápido)
        # model_name = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
        
        _embeddings_instance = SentenceTransformerEmbeddings(model_name=model_name)
        logger.info("✓ Embeddings manager inicializado")
    
    return _embeddings_instance


def clear_embeddings():
    """Limpa a instância singleton (útil para testes)"""
    global _embeddings_instance
    _embeddings_instance = None
    logger.info("🗑️ Cache de embeddings limpo")
