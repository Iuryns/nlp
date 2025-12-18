# intelligent_cache.py
"""
Sistema de Cache Inteligente para RAG
Versão TCC: 1.0 - Cache Semântico com Embeddings
"""

import json
import logging
import hashlib
from pathlib import Path
from typing import Dict, Optional, List, Tuple
from datetime import datetime, timedelta
import numpy as np
from sentence_transformers import util

from embeddings_manager import get_embeddings_manager

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class IntelligentCache:
    """
    Cache inteligente baseado em similaridade semântica
    
    Funcionalidades:
    - Cache de respostas por similaridade (não exato)
    - TTL (Time To Live) configurável
    - Estatísticas de hit/miss
    - Persistência em disco
    """
    
    def __init__(
        self,
        cache_file: str = "cache/rag_cache.json",
        similarity_threshold: float = 0.90,
        ttl_hours: int = 168,  # 7 dias
        max_cache_size: int = 1000
    ):
        """
        Inicializa cache inteligente
        
        Args:
            cache_file: Arquivo para persistência
            similarity_threshold: Threshold para considerar hit (0.90 = 90%)
            ttl_hours: Tempo de vida do cache em horas
            max_cache_size: Tamanho máximo do cache
        """
        self.cache_file = Path(cache_file)
        self.similarity_threshold = similarity_threshold
        self.ttl = timedelta(hours=ttl_hours)
        self.max_cache_size = max_cache_size
        
        # Cache em memória
        self.cache: Dict[str, Dict] = {}
        self.query_embeddings: Dict[str, np.ndarray] = {}
        
        # Estatísticas
        self.stats = {
            'hits': 0,
            'misses': 0,
            'total_queries': 0,
            'cache_saves': 0
        }
        
        # Embeddings manager
        self.embeddings_manager = get_embeddings_manager()
        
        # Carregar cache existente
        self.load_cache()
        
        logger.info(f"🗄️ IntelligentCache inicializado")
        logger.info(f"   Entradas: {len(self.cache)}")
        logger.info(f"   Threshold: {self.similarity_threshold:.0%}")
        logger.info(f"   TTL: {ttl_hours}h")
    
    def _generate_key(self, query: str) -> str:
        """Gera chave única para query"""
        return hashlib.md5(query.lower().strip().encode()).hexdigest()
    
    def _is_expired(self, entry: Dict) -> bool:
        """Verifica se entrada está expirada"""
        timestamp = datetime.fromisoformat(entry['timestamp'])
        return datetime.now() - timestamp > self.ttl
    
    def _cleanup_expired(self):
        """Remove entradas expiradas"""
        expired_keys = [
            key for key, entry in self.cache.items()
            if self._is_expired(entry)
        ]
        
        for key in expired_keys:
            del self.cache[key]
            if key in self.query_embeddings:
                del self.query_embeddings[key]
        
        if expired_keys:
            logger.info(f"🗑️ {len(expired_keys)} entradas expiradas removidas")
    
    def _cleanup_overflow(self):
        """Remove entradas mais antigas se cache estiver cheio"""
        if len(self.cache) <= self.max_cache_size:
            return
        
        # Ordenar por timestamp
        sorted_entries = sorted(
            self.cache.items(),
            key=lambda x: x[1]['timestamp']
        )
        
        # Manter apenas max_cache_size mais recentes
        to_remove = len(self.cache) - self.max_cache_size
        
        for key, _ in sorted_entries[:to_remove]:
            del self.cache[key]
            if key in self.query_embeddings:
                del self.query_embeddings[key]
        
        logger.info(f"🗑️ {to_remove} entradas antigas removidas (overflow)")
    
    def find_similar_query(self, query: str) -> Optional[Tuple[str, float, Dict]]:
        """
        Busca query similar no cache
        
        Args:
            query: Query do usuário
        
        Returns:
            Tupla (query_similar, score, cached_data) ou None
        """
        if not self.cache:
            return None
        
        # Gerar embedding da query
        query_embedding = self.embeddings_manager.embed_query(query)
        
        # Comparar com queries no cache
        best_match = None
        best_score = 0.0
        
        for cache_key, entry in self.cache.items():
            # Verificar se não está expirada
            if self._is_expired(entry):
                continue
            
            # Pegar embedding do cache
            if cache_key not in self.query_embeddings:
                # Recriar embedding se não estiver em memória
                cached_query = entry['query']
                self.query_embeddings[cache_key] = self.embeddings_manager.embed_query(cached_query)
            
            cached_embedding = self.query_embeddings[cache_key]
            
            # Calcular similaridade
            score = float(util.cos_sim(query_embedding, cached_embedding)[0][0])
            
            if score > best_score:
                best_score = score
                best_match = (entry['query'], score, entry)
        
        # Retornar se passar o threshold
        if best_match and best_score >= self.similarity_threshold:
            return best_match
        
        return None
    
    def get(self, query: str) -> Optional[Dict]:
        """
        Busca resposta no cache
        
        Args:
            query: Query do usuário
        
        Returns:
            Resposta cacheada ou None
        """
        self.stats['total_queries'] += 1
        
        # Limpar expirados periodicamente
        if self.stats['total_queries'] % 10 == 0:
            self._cleanup_expired()
        
        # Buscar similar
        result = self.find_similar_query(query)
        
        if result:
            similar_query, score, cached_data = result
            
            self.stats['hits'] += 1
            
            logger.info(f"✅ Cache HIT (score: {score:.2%})")
            logger.info(f"   Query original: {query[:50]}...")
            logger.info(f"   Query cacheada: {similar_query[:50]}...")
            
            # Atualizar timestamp e contador
            cache_key = self._generate_key(similar_query)
            self.cache[cache_key]['last_used'] = datetime.now().isoformat()
            self.cache[cache_key]['hit_count'] = self.cache[cache_key].get('hit_count', 0) + 1
            
            return cached_data['response']
        
        self.stats['misses'] += 1
        logger.info(f"❌ Cache MISS")
        
        return None
    
    def set(self, query: str, response: Dict):
        """
        Armazena resposta no cache
        
        Args:
            query: Query do usuário
            response: Resposta do RAG
        """
        cache_key = self._generate_key(query)
        
        # Gerar e armazenar embedding
        query_embedding = self.embeddings_manager.embed_query(query)
        self.query_embeddings[cache_key] = query_embedding
        
        # Armazenar no cache
        self.cache[cache_key] = {
            'query': query,
            'response': response,
            'timestamp': datetime.now().isoformat(),
            'last_used': datetime.now().isoformat(),
            'hit_count': 0
        }
        
        self.stats['cache_saves'] += 1
        
        # Limpar overflow
        self._cleanup_overflow()
        
        # Salvar em disco periodicamente
        if self.stats['cache_saves'] % 5 == 0:
            self.save_cache()
        
        logger.info(f"💾 Resposta cacheada (total: {len(self.cache)})")
    
    def load_cache(self):
        """Carrega cache do disco"""
        if not self.cache_file.exists():
            logger.info("ℹ️ Nenhum cache encontrado")
            return
        
        try:
            with open(self.cache_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            self.cache = data.get('cache', {})
            self.stats = data.get('stats', self.stats)
            
            # Limpar expirados
            self._cleanup_expired()
            
            logger.info(f"✓ Cache carregado: {len(self.cache)} entradas")
        
        except Exception as e:
            logger.error(f"❌ Erro ao carregar cache: {e}")
            self.cache = {}
    
    def save_cache(self):
        """Salva cache em disco"""
        try:
            # Garantir que diretório existe
            self.cache_file.parent.mkdir(parents=True, exist_ok=True)
            
            # Preparar dados (sem embeddings)
            data = {
                'cache': self.cache,
                'stats': self.stats,
                'metadata': {
                    'last_save': datetime.now().isoformat(),
                    'total_entries': len(self.cache)
                }
            }
            
            with open(self.cache_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            
            logger.info(f"✓ Cache salvo: {self.cache_file}")
        
        except Exception as e:
            logger.error(f"❌ Erro ao salvar cache: {e}")
    
    def clear(self):
        """Limpa todo o cache"""
        self.cache = {}
        self.query_embeddings = {}
        self.stats = {
            'hits': 0,
            'misses': 0,
            'total_queries': 0,
            'cache_saves': 0
        }
        self.save_cache()
        logger.info("🗑️ Cache limpo")
    
    def get_stats(self) -> Dict:
        """Retorna estatísticas do cache"""
        hit_rate = 0.0
        if self.stats['total_queries'] > 0:
            hit_rate = self.stats['hits'] / self.stats['total_queries']
        
        return {
            **self.stats,
            'hit_rate': hit_rate,
            'cache_size': len(self.cache),
            'avg_hits_per_entry': sum(e.get('hit_count', 0) for e in self.cache.values()) / max(len(self.cache), 1)
        }
    
    def print_stats(self):
        """Imprime estatísticas formatadas"""
        stats = self.get_stats()
        
        print("\n" + "="*80)
        print("🗄️ ESTATÍSTICAS DO CACHE")
        print("="*80)
        print(f"Total de queries: {stats['total_queries']}")
        print(f"Cache hits: {stats['hits']}")
        print(f"Cache misses: {stats['misses']}")
        print(f"Hit rate: {stats['hit_rate']:.1%}")
        print(f"Tamanho do cache: {stats['cache_size']} entradas")
        print(f"Média de hits por entrada: {stats['avg_hits_per_entry']:.1f}")
        print("="*80)

# ============================================================================
# SINGLETON GLOBAL
# ============================================================================

_cache_instance = None

def get_intelligent_cache() -> IntelligentCache:
    """Retorna instância singleton do cache"""
    global _cache_instance
    
    if _cache_instance is None:
        _cache_instance = IntelligentCache()
    
    return _cache_instance

# ============================================================================
# TESTE
# ============================================================================

if __name__ == "__main__":
    cache = get_intelligent_cache()
    
    # Testar cache
    query1 = "Quais são os benefícios da proteína?"
    query2 = "Quais os benefícios das proteínas?"  # Similar
    
    # Simular resposta
    response = {
        'resposta': 'Proteínas ajudam na construção muscular...',
        'fontes': [],
        'confianca': 0.95
    }
    
    # Armazenar
    cache.set(query1, response)
    
    # Buscar similar
    result = cache.get(query2)
    
    if result:
        print("✅ Cache funcionando!")
    
    # Estatísticas
    cache.print_stats()
