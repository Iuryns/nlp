# rag_chain.py
"""
RAG Chain Grounded-Only com Validação de Citações
Versão TCC: 3.0 - Com Cache Inteligente e Validação Completa
"""

import logging
from typing import List, Dict, Optional, Tuple
from datetime import datetime
import re

import google.generativeai as genai

# Imports LangChain com fallback
try:
    from langchain_core.documents import Document
except ImportError:
    from langchain.schema import Document

import config
from document_manager import DocumentManager, initialize_document_manager
from citation_validator import CitationValidator, get_citation_validator
from intelligent_cache import get_intelligent_cache

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class GroundedRAGChain:
    """
    RAG Chain operando exclusivamente em modo grounded
    
    Características:
    - Busca semântica otimizada com threshold configurável
    - Geração grounded-only (baseada apenas em documentos curados)
    - Validação automática de citações
    - Abstenção controlada quando não há evidências suficientes
    - Cache inteligente para respostas rápidas
    - Logging detalhado para análise
    """
    
    def __init__(
        self,
        doc_manager: DocumentManager,
        use_citation_validation: bool = True,
        use_cache: bool = True
    ):
        """
        Inicializa RAG Chain
        
        Args:
            doc_manager: Gerenciador de documentos
            use_citation_validation: Habilitar validação de citações
            use_cache: Habilitar cache inteligente
        """
        logger.info("🚀 Inicializando GroundedRAGChain...")
        
        self.doc_manager = doc_manager
        self.use_citation_validation = use_citation_validation
        self.use_cache = use_cache
        
        # Inicializar Gemini
        try:
            genai.configure(api_key=config.GOOGLE_API_KEY)
            self.model = genai.GenerativeModel(config.GEMINI_MODEL)
            logger.info(f"✓ Modelo Gemini inicializado: {config.GEMINI_MODEL}")
        except Exception as e:
            logger.error(f"❌ Erro ao inicializar Gemini: {e}")
            raise
        
        # Validador de citações
        if self.use_citation_validation:
            try:
                self.citation_validator = get_citation_validator()
                logger.info("✓ CitationValidator inicializado")
            except Exception as e:
                logger.warning(f"⚠️ Falha ao inicializar validador: {e}")
                self.use_citation_validation = False
        
        # Cache inteligente
        if self.use_cache:
            try:
                self.cache = get_intelligent_cache()
                logger.info("✓ Cache inteligente inicializado")
            except Exception as e:
                logger.warning(f"⚠️ Falha ao inicializar cache: {e}")
                self.use_cache = False
        
        # Estatísticas
        self.stats = {
            'total_queries': 0,
            'grounded_responses': 0,
            'abstentions': 0,
            'cache_hits': 0,
            'validation_failures': 0,
            'avg_confidence': []
        }
        
        logger.info("🤖 GroundedRAGChain inicializado")
        logger.info(f"   Validação de citações: {'✓' if use_citation_validation else '✗'}")
        logger.info(f"   Cache inteligente: {'✓' if use_cache else '✗'}")
    
    def retrieve_relevant_documents(
        self,
        query: str,
        k: int = 3,
        score_threshold: float = 0.6
    ) -> List[Document]:
        """
        Recupera documentos relevantes do vector store
        
        Args:
            query: Pergunta do usuário
            k: Número de documentos a recuperar
            score_threshold: Score mínimo de relevância (0.0 a 1.0)
        
        Returns:
            Lista de documentos relevantes
        """
        try:
            vectorstore = self.doc_manager.load_vectorstore()
            
            if not vectorstore:
                logger.error("❌ Vector store não disponível")
                return []
            
            # Busca com score de relevância
            docs_with_scores = vectorstore.similarity_search_with_relevance_scores(
                query,
                k=k
            )
            
            # Filtrar por threshold
            relevant_docs = [
                doc for doc, score in docs_with_scores
                if score >= score_threshold
            ]
            
            logger.info(f"📚 {len(relevant_docs)} documentos relevantes encontrados (threshold: {score_threshold})")
            
            # Log dos scores
            if relevant_docs:
                scores_str = ", ".join([f"{score:.2f}" for _, score in docs_with_scores[:len(relevant_docs)]])
                logger.info(f"   Scores: [{scores_str}]")
            
            return relevant_docs
        
        except Exception as e:
            logger.error(f"❌ Erro ao recuperar documentos: {e}")
            import traceback
            traceback.print_exc()
            return []
    
    def format_context_with_sources(
        self, 
        documents: List[Document]
    ) -> Tuple[str, List[Dict]]:
        """
        Formata contexto com citações numeradas
        
        Args:
            documents: Lista de documentos recuperados
        
        Returns:
            Tupla (contexto_formatado, lista_de_fontes)
        """
        if not documents:
            return "", []
        
        context_parts = []
        sources = []
        
        for i, doc in enumerate(documents, 1):
            metadata = doc.metadata
            
            # Extrair informações dos metadados
            filename = metadata.get('filename', 'documento_desconhecido')
            page = metadata.get('page', 'N/A')
            title = metadata.get('title', filename)
            evidence_level = metadata.get('evidence_level', '?')
            author = metadata.get('author', 'Desconhecido')
            year = metadata.get('year', 'N/A')
            
            # Adicionar ao contexto numerado
            context_parts.append(f"[Doc {i}] {doc.page_content}")
            
            # Adicionar à lista de fontes estruturada
            sources.append({
                'id': i,
                'filename': filename,
                'title': title,
                'page': page,
                'evidence_level': evidence_level,
                'author': author,
                'year': year,
                'relevance': metadata.get('relevance_score', 0)
            })
        
        context = "\n\n".join(context_parts)
        
        return context, sources
    
    def generate_grounded_response(
        self,
        query: str,
        context: str,
        sources: List[Dict],
        documents: List[Document],
        user_context: str = ""
    ) -> Dict:
        """
        Gera resposta fundamentada apenas no contexto fornecido
        
        Args:
            query: Pergunta do usuário
            context: Contexto dos documentos formatado
            sources: Lista de fontes estruturadas
            documents: Lista de documentos originais (para validação)
            user_context: Contexto do perfil do usuário
        
        Returns:
            Dict com resposta completa e metadados
        """
        # Construir prompt grounded
        prompt = config.GROUNDED_PROMPT_TEMPLATE.format(
            contexto_documentos=context,
            contexto_usuario=user_context if user_context else "Não disponível",
            pergunta=query
        )
        
        try:
            # Gerar resposta com o Gemini
            logger.info("🤖 Gerando resposta com Gemini...")
            response = self.model.generate_content(prompt)
            resposta_texto = response.text.strip()
            
            # Avaliar confiança da resposta
            confianca = self._evaluate_confidence(resposta_texto, context)
            
            # Verificar se é uma abstenção
            is_abstention = self._is_abstention(resposta_texto)
            
            # Montar resultado base
            result = {
                'resposta': resposta_texto,
                'fontes': sources,
                'confianca': confianca,
                'tipo_busca': 'abstention' if is_abstention else 'grounded',
                'num_contextos': len(sources),
                'timestamp': datetime.now().isoformat()
            }
            
            # ✅ VALIDAR CITAÇÕES (CORRIGIDO)
            if self.use_citation_validation and not is_abstention and documents:
                try:
                    logger.info("🔍 Validando citações...")
                    
                    # Preparar documentos no formato esperado pelo validador
                    # CitationValidator.validate_response espera:
                    # List[Tuple[str, float, str, Dict]]
                    docs_for_validation = [
                        (
                            doc.page_content,                          # content
                            1.0,                                       # score (placeholder)
                            doc.metadata.get('filename', ''),          # source
                            doc.metadata                               # metadata
                        )
                        for doc in documents if hasattr(doc, 'page_content')
                    ]
                    
                    # Chamar validador com argumentos nomeados
                    validation_result = self.citation_validator.validate_response(
                        response_text=resposta_texto,
                        retrieved_docs=docs_for_validation
                    )
                    
                    # Adicionar resultados da validação
                    result['validation'] = {
                        'is_valid': validation_result.is_valid,
                        'grounding_score': validation_result.grounding_score,
                        'citation_coverage': validation_result.citation_coverage,
                        'total_sentences': validation_result.total_sentences,
                        'cited_sentences': validation_result.cited_sentences,
                        'uncited_sentences': validation_result.uncited_sentences,
                        'invalid_citations': validation_result.invalid_citations
                    }
                    result['grounding_score'] = validation_result.grounding_score
                    
                    # Log da validação
                    status = "✅ VÁLIDA" if validation_result.is_valid else "⚠️ INVÁLIDA"
                    logger.info(f"📋 Validação: {status}")
                    logger.info(f"   Coverage: {validation_result.citation_coverage:.0%}")
                    logger.info(f"   Score: {validation_result.grounding_score:.2f}")
                    logger.info(f"   Sentenças citadas: {validation_result.cited_sentences}/{validation_result.total_sentences}")
                    
                    if not validation_result.is_valid:
                        self.stats['validation_failures'] += 1
                
                except Exception as e:
                    logger.warning(f"⚠️ Erro na validação de citações: {e}")
                    import traceback
                    traceback.print_exc()
                    # Continuar sem validação
            
            return result
        
        except Exception as e:
            logger.error(f"❌ Erro ao gerar resposta: {e}")
            import traceback
            traceback.print_exc()
            
            return {
                'resposta': "Desculpe, ocorreu um erro ao processar sua pergunta. Por favor, tente novamente.",
                'fontes': [],
                'confianca': 0.0,
                'tipo_busca': 'error',
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }
    
    def _evaluate_confidence(self, response: str, context: str) -> float:
        """
        Avalia confiança da resposta baseada em múltiplos fatores
        
        Args:
            response: Resposta gerada
            context: Contexto usado
        
        Returns:
            Score de confiança entre 0.0 e 1.0
        """
        score = 0.0
        
        # 1. Presença de citações [Doc X] (peso 40%)
        citations = re.findall(r'\[Doc \d+\]', response)
        citation_score = min(len(citations) / 3, 1.0) * 0.4
        score += citation_score
        
        # 2. Tamanho da resposta (peso 20%)
        # Respostas muito curtas podem ser incompletas
        length_score = min(len(response.split()) / 100, 1.0) * 0.2
        score += length_score
        
        # 3. Ausência de frases de incerteza (peso 20%)
        uncertainty_phrases = [
            'não tenho informações',
            'não posso afirmar',
            'não há evidências',
            'não encontrei',
            'desculpe'
        ]
        has_uncertainty = any(phrase in response.lower() for phrase in uncertainty_phrases)
        uncertainty_score = 0.0 if has_uncertainty else 0.2
        score += uncertainty_score
        
        # 4. Sobreposição com contexto (peso 20%)
        # Quanto mais a resposta usa termos do contexto, melhor
        response_words = set(response.lower().split())
        context_words = set(context.lower().split())
        
        if context_words:
            overlap = len(response_words & context_words) / len(context_words)
            overlap_score = min(overlap, 1.0) * 0.2
            score += overlap_score
        
        return min(score, 1.0)
    
    def _is_abstention(self, response: str) -> bool:
        """
        Verifica se resposta é uma abstenção (sem informação suficiente)
        
        Args:
            response: Resposta gerada
        
        Returns:
            True se é abstenção
        """
        abstention_indicators = [
            'não tenho informações suficientes',
            'não posso responder',
            'não há evidências',
            'não encontrei informações',
            'não consigo fornecer',
            'não há dados disponíveis',
            'documentos não contêm',
            'base de conhecimento não possui'
        ]
        
        response_lower = response.lower()
        return any(indicator in response_lower for indicator in abstention_indicators)
    
    def process_query_grounded(
        self,
        query: str,
        user_context: str = "",
        k: int = 5,
        score_threshold: float = 0.5
    ) -> Dict:
        """
        Processa query no modo grounded-only (pipeline completo)
        
        Args:
            query: Pergunta do usuário
            user_context: Contexto do perfil do usuário
            k: Número de documentos a recuperar
            score_threshold: Score mínimo de relevância
        
        Returns:
            Dict com resposta completa, fontes e metadados
        """
        self.stats['total_queries'] += 1
        logger.info(f"🔍 Processando query (modo grounded): {query[:100]}...")
        
        # 1. VERIFICAR CACHE
        if self.use_cache:
            cached_response = self.cache.get(query)
            if cached_response:
                self.stats['cache_hits'] += 1
                logger.info("⚡ Resposta recuperada do cache (RÁPIDO!)")
                cached_response['from_cache'] = True
                return cached_response
        
        # 2. RECUPERAR DOCUMENTOS RELEVANTES
        documents = self.retrieve_relevant_documents(
            query=query,
            k=k,
            score_threshold=score_threshold
        )
        
        # 3. VERIFICAR SE HÁ DOCUMENTOS SUFICIENTES
        if not documents:
            logger.warning("⚠️ Nenhum documento relevante encontrado")
            
            abstention_response = {
                'resposta': config.ABSTENTION_MESSAGE,
                'fontes': [],
                'confianca': 0.0,
                'tipo_busca': 'abstention',
                'num_contextos': 0,
                'timestamp': datetime.now().isoformat()
            }
            
            self.stats['abstentions'] += 1
            
            # Cache abstenção também (para evitar reprocessamento)
            if self.use_cache:
                self.cache.set(query, abstention_response)
            
            return abstention_response
        
        # 4. FORMATAR CONTEXTO COM FONTES
        context, sources = self.format_context_with_sources(documents)
        
        # 5. GERAR RESPOSTA GROUNDED
        result = self.generate_grounded_response(
            query=query,
            context=context,
            sources=sources,
            documents=documents,
            user_context=user_context
        )
        
        # 6. ATUALIZAR ESTATÍSTICAS
        if result['tipo_busca'] == 'grounded':
            self.stats['grounded_responses'] += 1
        elif result['tipo_busca'] == 'abstention':
            self.stats['abstentions'] += 1
        
        self.stats['avg_confidence'].append(result['confianca'])
        
        # 7. ARMAZENAR NO CACHE
        if self.use_cache and result['tipo_busca'] != 'error':
            self.cache.set(query, result)
        
        # 8. LOG FINAL
        logger.info(f"✓ Resposta gerada:")
        logger.info(f"   Tipo: {result['tipo_busca']}")
        logger.info(f"   Confiança: {result['confianca']:.2%}")
        logger.info(f"   Fontes: {len(sources)}")
        
        if 'validation' in result:
            is_valid = result['validation'].get('is_valid', False)
            logger.info(f"   Validação: {'✅' if is_valid else '⚠️'}")
        
        return result
    
    def get_stats(self) -> Dict:
        """Retorna estatísticas do RAG Chain"""
        avg_conf = 0.0
        if self.stats['avg_confidence']:
            avg_conf = sum(self.stats['avg_confidence']) / len(self.stats['avg_confidence'])
        
        cache_hit_rate = 0.0
        if self.use_cache and self.stats['total_queries'] > 0:
            cache_hit_rate = self.stats['cache_hits'] / self.stats['total_queries']
        
        return {
            'total_queries': self.stats['total_queries'],
            'grounded_responses': self.stats['grounded_responses'],
            'abstentions': self.stats['abstentions'],
            'cache_hits': self.stats['cache_hits'],
            'cache_hit_rate': cache_hit_rate,
            'validation_failures': self.stats['validation_failures'],
            'avg_confidence': avg_conf
        }
    
    def print_stats(self):
        """Imprime estatísticas formatadas no console"""
        stats = self.get_stats()
        
        print("\n" + "="*80)
        print("📊 ESTATÍSTICAS DO RAG CHAIN")
        print("="*80)
        print(f"Total de queries: {stats['total_queries']}")
        print(f"Respostas grounded: {stats['grounded_responses']}")
        print(f"Abstenções: {stats['abstentions']}")
        
        if self.use_cache:
            print(f"\n🗄️ CACHE:")
            print(f"  Cache hits: {stats['cache_hits']}")
            print(f"  Cache hit rate: {stats['cache_hit_rate']:.1%}")
        
        if self.use_citation_validation:
            print(f"\n📋 VALIDAÇÃO:")
            print(f"  Falhas de validação: {stats['validation_failures']}")
        
        print(f"\n🎯 QUALIDADE:")
        print(f"  Confiança média: {stats['avg_confidence']:.1%}")
        print("="*80)


# ============================================================================
# SINGLETON GLOBAL
# ============================================================================

_rag_chain_instance = None

def initialize_grounded_rag_chain() -> GroundedRAGChain:
    """
    Inicializa e retorna instância singleton do RAG Chain
    
    Returns:
        Instância única do GroundedRAGChain
    """
    global _rag_chain_instance
    
    if _rag_chain_instance is None:
        logger.info("🚀 Inicializando GroundedRAGChain (singleton)...")
        
        # Inicializar DocumentManager
        doc_manager = initialize_document_manager()
        
        # Criar RAG Chain
        _rag_chain_instance = GroundedRAGChain(
            doc_manager=doc_manager,
            use_citation_validation=True,
            use_cache=True
        )
        
        logger.info("✓ GroundedRAGChain inicializado com sucesso")
    
    return _rag_chain_instance

def get_rag_chain() -> GroundedRAGChain:
    """
    Retorna instância singleton do RAG Chain
    
    Returns:
        GroundedRAGChain instance
    """
    return initialize_grounded_rag_chain()


# ============================================================================
# TESTE
# ============================================================================

if __name__ == "__main__":
    print("=" * 80)
    print("🧪 TESTE DO RAG CHAIN GROUNDED")
    print("=" * 80)
    
    try:
        # Inicializar RAG Chain
        rag = initialize_grounded_rag_chain()
        
        # Query de teste
        query = "Quantas refeições são recomendadas por dia?"
        print(f"\n📝 Query: {query}")
        
        # Primeira execução (sem cache)
        print("\n⏳ Processando (primeira vez - sem cache)...")
        import time
        start = time.time()
        result = rag.process_query_grounded(query, k=5, score_threshold=0.5)
        elapsed1 = time.time() - start
        
        print(f"\n✓ Resposta gerada em {elapsed1:.2f}s")
        print(f"  Tipo: {result['tipo_busca']}")
        print(f"  Confiança: {result['confianca']:.1%}")
        print(f"  Fontes: {len(result.get('fontes', []))}")
        print(f"  Do cache: {result.get('from_cache', False)}")
        
        if result.get('validation'):
            val = result['validation']
            print(f"  Validação: {'✅ VÁLIDA' if val['is_valid'] else '⚠️ INVÁLIDA'}")
            print(f"  Coverage: {val['citation_coverage']:.0%}")
        
        print(f"\n📄 Resposta:\n{result['resposta'][:300]}...")
        
        # Segunda execução (com cache)
        print("\n⏳ Processando (segunda vez - com cache)...")
        start = time.time()
        result2 = rag.process_query_grounded(query)
        elapsed2 = time.time() - start
        
        print(f"\n✓ Resposta gerada em {elapsed2:.2f}s")
        print(f"  Do cache: {result2.get('from_cache', False)}")
        
        if result2.get('from_cache'):
            speedup = elapsed1 / elapsed2
            print(f"\n⚡ SPEEDUP: {speedup:.1f}x mais rápido!")
        
        # Estatísticas
        rag.print_stats()
        
        if rag.use_cache:
            print("\n" + "=" * 80)
            rag.cache.print_stats()
    
    except Exception as e:
        print(f"\n❌ Erro: {e}")
        import traceback
        traceback.print_exc()
    
    print("\n" + "=" * 80)
    print("✅ TESTE CONCLUÍDO")
    print("=" * 80)
