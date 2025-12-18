# embeddings_manager.py
"""
Gerenciador de Embeddings (Singleton)
Versão TCC: 2.0 - Otimizado com Cache e Singleton
"""

import logging
from typing import List
import numpy as np
from sentence_transformers import SentenceTransformer
from langchain_huggingface import HuggingFaceEmbeddings

import config

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class EmbeddingsManager:
    """
    Gerenciador singleton de embeddings
    
    Garante que apenas uma instância do modelo seja carregada na memória,
    economizando recursos e tempo de inicialização.
    """
    
    _instance = None
    _initialized = False
    
    def __new__(cls):
        """Implementação do padrão Singleton"""
        if cls._instance is None:
            cls._instance = super(EmbeddingsManager, cls).__new__(cls)
        return cls._instance
    
    def __init__(self):
        """Inicializa o gerenciador de embeddings"""
        # Evitar reinicialização
        if self._initialized:
            return
        
        logger.info("🚀 Inicializando embeddings manager (singleton)")
        
        try:
            # Carregar modelo
            logger.info(f"🔄 Carregando modelo: {config.EMBEDDINGS_MODEL}")
            
            self.model = SentenceTransformer(config.EMBEDDINGS_MODEL)
            
            # Configurar para uso com LangChain
            self.embeddings = HuggingFaceEmbeddings(
                model_name=config.EMBEDDINGS_MODEL,
                model_kwargs={'device': 'cpu'},
                encode_kwargs={
                    'normalize_embeddings': True,
                    'batch_size': 32
                }
            )
            
            logger.info("✓ Modelo carregado com sucesso")
            logger.info(f"   Dimensão: {self.model.get_sentence_embedding_dimension()}")
            
            self._initialized = True
            logger.info("✓ Embeddings manager inicializado")
        
        except Exception as e:
            logger.error(f"❌ Erro ao inicializar embeddings: {e}")
            raise
    
    def embed_query(self, text: str) -> np.ndarray:
        """
        Gera embedding para uma query
        
        Args:
            text: Texto da query
        
        Returns:
            Array numpy com embedding
        """
        try:
            embedding = self.model.encode(text, convert_to_numpy=True)
            return embedding
        except Exception as e:
            logger.error(f"❌ Erro ao gerar embedding: {e}")
            raise
    
    def embed_documents(self, texts: List[str]) -> List[np.ndarray]:
        """
        Gera embeddings para múltiplos documentos
        
        Args:
            texts: Lista de textos
        
        Returns:
            Lista de embeddings
        """
        try:
            embeddings = self.model.encode(
                texts,
                convert_to_numpy=True,
                show_progress_bar=True,
                batch_size=32
            )
            return embeddings
        except Exception as e:
            logger.error(f"❌ Erro ao gerar embeddings: {e}")
            raise
    
    def get_langchain_embeddings(self) -> HuggingFaceEmbeddings:
        """
        Retorna objeto de embeddings compatível com LangChain
        
        Returns:
            HuggingFaceEmbeddings configurado
        """
        return self.embeddings
    
    def get_dimension(self) -> int:
        """
        Retorna dimensão dos embeddings
        
        Returns:
            Dimensão do vetor de embedding
        """
        return self.model.get_sentence_embedding_dimension()
    
    def calculate_similarity(self, text1: str, text2: str) -> float:
        """
        Calcula similaridade cosseno entre dois textos
        
        Args:
            text1: Primeiro texto
            text2: Segundo texto
        
        Returns:
            Score de similaridade (0.0 a 1.0)
        """
        try:
            from sentence_transformers import util
            
            emb1 = self.embed_query(text1)
            emb2 = self.embed_query(text2)
            
            similarity = float(util.cos_sim(emb1, emb2)[0][0])
            
            return similarity
        except Exception as e:
            logger.error(f"❌ Erro ao calcular similaridade: {e}")
            return 0.0
    
    def is_initialized(self) -> bool:
        """
        Verifica se o gerenciador está inicializado
        
        Returns:
            True se inicializado
        """
        return self._initialized
    
    def get_model_info(self) -> dict:
        """
        Retorna informações sobre o modelo
        
        Returns:
            Dict com informações do modelo
        """
        return {
            'model_name': config.EMBEDDINGS_MODEL,
            'dimension': self.get_dimension(),
            'initialized': self._initialized,
            'device': 'cpu'
        }

# ============================================================================
# SINGLETON GLOBAL
# ============================================================================

_embeddings_instance = None

def get_embeddings_manager() -> EmbeddingsManager:
    """
    Retorna instância singleton do embeddings manager
    
    Returns:
        Instância única do EmbeddingsManager
    """
    global _embeddings_instance
    
    if _embeddings_instance is None:
        _embeddings_instance = EmbeddingsManager()
    
    return _embeddings_instance

# ============================================================================
# FUNÇÕES DE CONVENIÊNCIA
# ============================================================================

def embed_query(text: str) -> np.ndarray:
    """
    Função de conveniência para gerar embedding de query
    
    Args:
        text: Texto da query
    
    Returns:
        Embedding
    """
    manager = get_embeddings_manager()
    return manager.embed_query(text)

def embed_documents(texts: List[str]) -> List[np.ndarray]:
    """
    Função de conveniência para gerar embeddings de documentos
    
    Args:
        texts: Lista de textos
    
    Returns:
        Lista de embeddings
    """
    manager = get_embeddings_manager()
    return manager.embed_documents(texts)

def get_langchain_embeddings() -> HuggingFaceEmbeddings:
    """
    Função de conveniência para obter embeddings do LangChain
    
    Returns:
        HuggingFaceEmbeddings configurado
    """
    manager = get_embeddings_manager()
    return manager.get_langchain_embeddings()

def calculate_similarity(text1: str, text2: str) -> float:
    """
    Função de conveniência para calcular similaridade
    
    Args:
        text1: Primeiro texto
        text2: Segundo texto
    
    Returns:
        Score de similaridade (0.0 a 1.0)
    """
    manager = get_embeddings_manager()
    return manager.calculate_similarity(text1, text2)

# ============================================================================
# TESTE
# ============================================================================

if __name__ == "__main__":
    print("=" * 80)
    print("🧪 TESTE DO EMBEDDINGS MANAGER")
    print("=" * 80)
    
    # Testar singleton
    print("\n1. Testando singleton...")
    manager1 = get_embeddings_manager()
    manager2 = get_embeddings_manager()
    
    if manager1 is manager2:
        print("✓ Singleton funcionando (mesma instância)")
    else:
        print("❌ Erro: instâncias diferentes")
    
    # Testar embedding
    print("\n2. Testando embedding de query...")
    text = "Quais são os benefícios da proteína?"
    embedding = manager1.embed_query(text)
    print(f"✓ Embedding gerado: dimensão {len(embedding)}")
    
    # Testar similaridade
    print("\n3. Testando similaridade...")
    text1 = "Quais são os benefícios da proteína?"
    text2 = "Benefícios das proteínas para a saúde"
    text3 = "Como fazer um bolo de chocolate?"
    
    sim1 = manager1.calculate_similarity(text1, text2)
    sim2 = manager1.calculate_similarity(text1, text3)
    
    print(f"Similaridade (texto1 vs texto2): {sim1:.2%}")
    print(f"Similaridade (texto1 vs texto3): {sim2:.2%}")
    
    if sim1 > sim2:
        print("✓ Similaridade funcionando corretamente")
    
    # Informações do modelo
    print("\n4. Informações do modelo:")
    info = manager1.get_model_info()
    for key, value in info.items():
        print(f"   {key}: {value}")
    
    print("\n" + "=" * 80)
    print("✅ TESTE CONCLUÍDO")
    print("=" * 80)
