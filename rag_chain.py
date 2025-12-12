# rag_chain.py
"""
Sistema RAG Grounded-Only com Validação de Citações
Versão TCC: 3.0 - Exclusivamente baseado em corpus científico
"""

import logging
import time
from typing import List, Tuple, Dict, Optional
from functools import lru_cache
import hashlib
import os
import re

import google.generativeai as genai
from langchain_community.vectorstores import Chroma

import config
from embeddings_manager import get_embeddings
from citation_validator import get_citation_validator

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class GroundedRAGChain:
    """
    RAG Chain com fundamentação exclusiva em corpus científico
    
    Princípios:
    1. TODAS as respostas devem citar documentos
    2. Abstenção controlada quando não há evidência suficiente
    3. Validação automática de citações
    4. Hierarquia de evidência científica
    """
    
    def __init__(self, api_key: str, vectorstore_path: str = "./vectorstore"):
        self.api_key = api_key
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel(config.MODEL_NAME)
        
        try:
            self.embeddings = get_embeddings()
        except Exception as e:
            logger.error(f"Erro ao obter embeddings: {e}")
            raise
        
        self.vectorstore = None
        self.load_vectorstore(vectorstore_path)
        
        # 🆕 Validator de citações
        self.citation_validator = get_citation_validator()
        
        # Cache de respostas
        self.response_cache = {}
        
        logger.info(f"✓ GroundedRAGChain inicializado (Modelo: {config.MODEL_NAME})")
        logger.info(f"✓ Modo: GROUNDED-ONLY (abstenção ativada)")
    
    def load_vectorstore(self, vectorstore_path: str) -> None:
        """Carrega o vector store"""
        try:
            self.vectorstore = Chroma(
                persist_directory=vectorstore_path,
                embedding_function=self.embeddings,
                collection_name="nutrition_docs_curated"
            )
            logger.info("✓ Vector store carregado")
        except Exception as e:
            logger.warning(f"⚠️ Vector store não disponível: {e}")
    
    def expand_query(self, query: str) -> List[str]:
        """Expande query com sinônimos específicos de nutrição"""
        query_lower = query.lower()
        queries = [query]
        
        # Padrão 1: Frequência de refeições
        if any(term in query_lower for term in ['quantas vezes', 'quantas refeições', 'frequência']):
            queries.extend([
                "número de refeições por dia",
                "frequência alimentar ideal",
                "organização horário refeições"
            ])
        
        # Padrão 2: Alimentos in natura
        elif any(term in query_lower for term in ['in natura', 'alimentos naturais']):
            queries.extend([
                "alimentos in natura minimamente processados",
                "classificação alimentos processamento",
                "alimentos frescos naturais"
            ])
        
        # Padrão 3: Receitas
        elif any(term in query_lower for term in ['receita', 'como fazer', 'como preparar']):
            ingredients = ['banana', 'aveia', 'frango', 'arroz', 'feijão']
            for ingredient in ingredients:
                if ingredient in query_lower:
                    queries.extend([
                        f"preparação {ingredient}",
                        f"receita saudável {ingredient}"
                    ])
                    break
        
        # Sempre adicionar versão genérica
        queries.append(f"alimentação saudável {query_lower}")
        
        # Remover duplicatas
        seen = set()
        unique = []
        for q in queries:
            if q.lower() not in seen:
                seen.add(q.lower())
                unique.append(q)
        
        logger.info(f"🔍 Query expandida: {len(unique)} variações")
        return unique[:8]
    
    def retrieve_context_enhanced(self, query: str, k: int = 5) -> List[Tuple[str, float, str, Dict]]:
        """
        Recuperação otimizada com priorização por evidência
        
        Returns:
            Lista de (content, similarity, source, metadata)
        """
        if self.vectorstore is None:
            logger.warning("❌ Vector store não disponível")
            return []
        
        try:
            # Expandir query
            queries = self.expand_query(query)
            
            # Buscar com todas as variações
            all_results = {}
            
            for query_variant in queries:
                try:
                    results_with_scores = self.vectorstore.similarity_search_with_score(
                        query_variant,
                        k=k
                    )
                    
                    for doc, distance in results_with_scores:
                        chunk_id = doc.metadata.get('chunk_id', str(hash(doc.page_content)))
                        
                        # Converter distância para similaridade
                        similarity = 1.0 / (1.0 + distance)
                        
                        # 🆕 BOOST por nível de evidência
                        evidence_score = doc.metadata.get('evidence_score', 0.4)
                        boosted_similarity = similarity * (0.7 + 0.3 * evidence_score)
                        
                        # Guardar o melhor score
                        if chunk_id not in all_results or boosted_similarity > all_results[chunk_id][1]:
                            all_results[chunk_id] = (doc, boosted_similarity, query_variant)
                
                except Exception as e:
                    logger.warning(f"⚠️ Erro na variação '{query_variant}': {e}")
                    continue
            
            if not all_results:
                logger.warning(f"⚠️ Nenhum documento recuperado para: '{query}'")
                return []
            
            # Ordenar por score (com boost de evidência)
            sorted_results = sorted(
                all_results.values(),
                key=lambda x: x[1],
                reverse=True
            )[:k]
            
            # Formatar resultados
            formatted_results = []
            for doc, score, matched_query in sorted_results:
                formatted_results.append((
                    doc.page_content,
                    score,
                    doc.metadata.get('source', 'Desconhecido'),
                    doc.metadata
                ))
            
            # Log detalhado
            if formatted_results:
                scores_str = ", ".join([f"{s:.0%}" for _, s, _, _ in formatted_results])
                top_source = formatted_results[0][3].get('title', 'N/A')
                top_evidence = formatted_results[0][3].get('evidence_level', '?')
                
                logger.info(f"✓ {len(formatted_results)} docs recuperados (scores: {scores_str})")
                logger.info(f"  📄 Top: {top_source} (Evidência: {top_evidence})")
            
            return formatted_results
        
        except Exception as e:
            logger.error(f"❌ Erro na recuperação: {e}")
            import traceback
            traceback.print_exc()
            return []
    
    def evaluate_retrieval_quality(self, context_list: List[Tuple]) -> Dict:
        """
        🆕 Avalia se recuperação é suficiente para resposta grounded
        
        Returns:
            Dict com decisão: 'grounded' ou 'abstain'
        """
        if not context_list:
            return {
                "decision": "abstain",
                "reason": "Nenhum documento recuperado",
                "confidence": 0.0,
                "avg_similarity": 0.0,
                "avg_evidence": 0.0
            }
        
        # Calcular métricas
        similarities = [score for _, score, _, _ in context_list]
        evidence_scores = [meta.get('evidence_score', 0.4) for _, _, _, meta in context_list]
        
        avg_similarity = sum(similarities) / len(similarities)
        max_similarity = max(similarities)
        avg_evidence = sum(evidence_scores) / len(evidence_scores)
        
        # 🆕 Decisão baseada em thresholds
        # Combinação de similaridade E nível de evidência
        combined_score = avg_similarity * avg_evidence
        
        if max_similarity >= config.SIMILARITY_THRESHOLD and avg_evidence >= config.MIN_EVIDENCE_SCORE:
            decision = "grounded"
            reason = f"Documentos relevantes (sim: {avg_similarity:.0%}, evid: {avg_evidence:.0%})"
        elif combined_score >= config.ABSTENTION_THRESHOLD:
            decision = "grounded"
            reason = f"Documentos moderados (score combinado: {combined_score:.0%})"
        else:
            decision = "abstain"
            reason = f"Evidência insuficiente (sim: {avg_similarity:.0%}, evid: {avg_evidence:.0%})"
        
        return {
            "decision": decision,
            "reason": reason,
            "confidence": combined_score,
            "avg_similarity": avg_similarity,
            "max_similarity": max_similarity,
            "avg_evidence": avg_evidence,
            "num_docs": len(context_list)
        }
    
    def format_source_citation(self, source: str, metadata: Dict, index: int) -> str:
        """Formata citação profissional"""
        title = metadata.get('title', os.path.splitext(os.path.basename(source))[0])
        page = metadata.get('page')
        evidence = metadata.get('evidence_level', '?')
        
        page_info = f", p. {int(page) + 1}" if page is not None else ""
        
        citation = f"📄 **[Doc {index}]** {title}{page_info} (Nível {evidence})"
        return citation
    
    def create_sources_list(self, context_list: List[Tuple]) -> Dict[int, Dict]:
        """Cria lista estruturada de fontes"""
        sources_dict = {}
        
        for idx, (content, score, source, metadata) in enumerate(context_list, 1):
            citation = self.format_source_citation(source, metadata, idx)
            
            sources_dict[idx] = {
                "citation": citation,
                "filename": metadata.get('filename', os.path.basename(source)),
                "title": metadata.get('title', 'N/A'),
                "page": metadata.get('page'),
                "score": score,
                "evidence_level": metadata.get('evidence_level', '?'),
                "evidence_score": metadata.get('evidence_score', 0.4),
                "source_path": source,
                "metadata": metadata,
                "content_preview": content[:200]
            }
        
        return sources_dict
    
    def _generate_cache_key(self, query: str, context_str: str) -> str:
        """Gera chave de cache"""
        combined = f"{query}_{context_str}"
        return hashlib.md5(combined.encode()).hexdigest()
    
    def _retry_api_call(self, func, *args, **kwargs):
        """Retry com backoff exponencial"""
        for attempt in range(config.MAX_RETRIES):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                error_str = str(e)
                if "429" in error_str or "quota" in error_str.lower():
                    if attempt < config.MAX_RETRIES - 1:
                        wait_time = config.RETRY_DELAY * (2 ** attempt)
                        logger.warning(f"⏳ Quota exceeded, aguardando {wait_time}s...")
                        time.sleep(wait_time)
                        continue
                    else:
                        raise Exception("API quota exceeded. Aguarde alguns minutos.")
                
                if attempt < config.MAX_RETRIES - 1:
                    wait_time = config.RETRY_DELAY
                    logger.warning(f"⚠️ Tentativa {attempt + 1} falhou, retrying...")
                    time.sleep(wait_time)
                    continue
                else:
                    raise
        
        raise Exception("Falha após todas as tentativas")
    
    def generate_grounded_response(
        self,
        query: str,
        context_list: List[Tuple],
        evaluation: Dict,
        user_context: str = ""
    ) -> Dict:
        """
        🆕 Gera resposta GROUNDED-ONLY com validação de citações
        """
        # Cache
        context_str = str([(c[:50], s) for c, s, _, _ in context_list]) if context_list else "empty"
        cache_key = self._generate_cache_key(query, context_str)
        
        if config.ENABLE_CACHE and cache_key in self.response_cache:
            cached_time, cached_response = self.response_cache[cache_key]
            if time.time() - cached_time < config.CACHE_TTL:
                logger.info("✓ Resposta recuperada do cache")
                return cached_response
        
        decision = evaluation['decision']
        
        # 🆕 DECISÃO: Grounded ou Abstenção
        if decision == "abstain":
            return self._generate_abstention_response(query, evaluation)
        
        # 🆕 MODO GROUNDED: Usar APENAS documentos
        sources_dict = self.create_sources_list(context_list)
        
        formatted_context = "\n\n".join([
            f"**{sources_dict[i+1]['citation']}**\n"
            f"Conteúdo:\n{content}\n"
            for i, (content, score, source, metadata) in enumerate(context_list)
        ])
        
        prompt = config.GROUNDED_RESPONSE_TEMPLATE.format(
            system_prompt=config.SYSTEM_PROMPT_GROUNDED,
            formatted_context=formatted_context,
            query=query,
            user_context=user_context
        )
        
        try:
            generation_config = genai.types.GenerationConfig(
                temperature=config.TEMPERATURE,
                max_output_tokens=config.MAX_TOKENS,
            )
            
            safety_settings = [
                {"category": "HARM_CATEGORY_HARASSMENT", "threshold": "BLOCK_NONE"},
                {"category": "HARM_CATEGORY_HATE_SPEECH", "threshold": "BLOCK_NONE"},
                {"category": "HARM_CATEGORY_SEXUALLY_EXPLICIT", "threshold": "BLOCK_NONE"},
                {"category": "HARM_CATEGORY_DANGEROUS_CONTENT", "threshold": "BLOCK_NONE"}
            ]
            
            logger.info(f"🤖 Gerando resposta grounded...")
            
            response = self._retry_api_call(
                self.model.generate_content,
                prompt,
                generation_config=generation_config,
                safety_settings=safety_settings
            )
            
            response_text = response.text
            
            # 🆕 VALIDAÇÃO DE CITAÇÕES
            if config.ENABLE_CITATION_VALIDATION:
                validation_result = self.citation_validator.validate_response(
                    response_text,
                    context_list
                )
                
                logger.info(f"📊 Validação: Score={validation_result.grounding_score:.2f}, "
                          f"Coverage={validation_result.citation_coverage:.0%}")
                
                # 🆕 Se validação falhou, regenerar ou abortar
                if not validation_result.is_valid:
                    logger.warning("⚠️ Resposta NÃO passou na validação de citações!")
                    logger.warning(f"  {validation_result.validation_report}")
                    
                    # Adicionar aviso na resposta
                    response_text += "\n\n⚠️ **Nota de Transparência:** Esta resposta teve baixa cobertura de citações."
            
            # 🆕 Adicionar seção de fontes
            sources_section = "\n\n---\n\n### 📚 Fontes Científicas Consultadas\n\n"
            for idx, info in sources_dict.items():
                page_display = f" (p. {int(info['page']) + 1})" if info.get('page') is not None else ""
                sources_section += f"- **[Doc {idx}]** {info['title']}{page_display}\n"
                sources_section += f"  Nível de Evidência: {info['evidence_level']} | Relevância: {info['score']:.0%}\n"
            
            response_text += sources_section
            
            # Preparar resultado
            sources_list = [
                {
                    "id": idx,
                    "filename": info['filename'],
                    "title": info['title'],
                    "page": int(info['page']) + 1 if info.get('page') is not None else None,
                    "relevance": info['score'],
                    "evidence_level": info['evidence_level'],
                    "path": info['source_path'],
                    "type": "scientific_document"
                }
                for idx, info in sources_dict.items()
            ]
            
            result = {
                "resposta": response_text,
                "fontes": sources_list,
                "fontes_formatadas": [info['citation'] for info in sources_dict.values()],
                "confianca": evaluation['confidence'],
                "num_contextos": len(context_list),
                "tipo_busca": "grounded",
                "evaluation": evaluation,
                "validation": validation_result.__dict__ if config.ENABLE_CITATION_VALIDATION else None,
                "grounding_score": validation_result.grounding_score if config.ENABLE_CITATION_VALIDATION else evaluation['confidence']
            }
            
            # Cache
            if config.ENABLE_CACHE:
                self.response_cache[cache_key] = (time.time(), result)
            
            logger.info(f"✓ Resposta grounded gerada (fontes: {len(sources_list)})")
            
            return result
        
        except Exception as e:
            logger.error(f"❌ Erro ao gerar resposta: {e}")
            
            return {
                "resposta": "❌ Erro ao gerar resposta. Tente novamente.",
                "fontes": [],
                "fontes_formatadas": [],
                "confianca": 0.0,
                "num_contextos": 0,
                "tipo_busca": "error",
                "error": str(e)
            }
    
    def _generate_abstention_response(self, query: str, evaluation: Dict) -> Dict:
        """🆕 Gera resposta de abstenção controlada"""
        from document_curator import get_document_curator
        
        curator = get_document_curator()
        corpus_summary = curator.generate_corpus_summary()
        
        abstention_text = config.ABSTENTION_MESSAGES['low_relevance'].format(
            corpus_summary=corpus_summary
        )
        
        logger.info(f"🚫 Abstenção ativada: {evaluation['reason']}")
        
        return {
            "resposta": abstention_text,
            "fontes": [],
            "fontes_formatadas": [],
            "confianca": evaluation['confidence'],
            "num_contextos": evaluation.get('num_docs', 0),
            "tipo_busca": "abstention",
            "evaluation": evaluation,
            "grounding_score": 0.0
        }
    
    def process_query_grounded(self, query: str, user_context: str = "") -> Dict:
        """🆕 Processa query no modo grounded-only"""
        logger.info(f"🔍 Processando (GROUNDED): {query[:80]}...")
        
        # Recuperar contexto
        context = self.retrieve_context_enhanced(query, k=config.TOP_K_RESULTS)
        
        # Avaliar qualidade da recuperação
        evaluation = self.evaluate_retrieval_quality(context)
        
        logger.info(f"📊 {evaluation['reason']}")
        
        # Gerar resposta (grounded ou abstenção)
        response = self.generate_grounded_response(
            query=query,
            context_list=context,
            evaluation=evaluation,
            user_context=user_context
        )
        
        return response

def initialize_grounded_rag_chain() -> GroundedRAGChain:
    """Inicializa RAG Chain no modo grounded-only"""
    return GroundedRAGChain(
        api_key=config.GEMINI_API_KEY,
        vectorstore_path=config.VECTORSTORE_PATH
    )
