# rag_chain.py
"""
Sistema RAG Otimizado - FASE 1
- Query Expansion inteligente
- Busca múltipla com deduplicação
- Thresholds ajustados
- K aumentado para 5
- Logs detalhados
- Transparência total nas fontes
Versão: 4.0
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

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class IntelligentRAGChain:
    """RAG Chain com busca otimizada e transparência total"""
    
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
        
        # 🔥 THRESHOLDS OTIMIZADOS
        self.very_high_threshold = 0.35  # Docs como fonte primária
        self.high_threshold = 0.25       # Híbrido enriquecido
        self.medium_threshold = 0.18     # Híbrido leve
        
        self.response_cache = {}
        
        logger.info(f"✓ RAGChain inicializado (Modelo: {config.MODEL_NAME})")
        logger.info(f"✓ Thresholds: VeryHigh≥{self.very_high_threshold:.0%}, High≥{self.high_threshold:.0%}, Med≥{self.medium_threshold:.0%}")
    
    def load_vectorstore(self, vectorstore_path: str) -> None:
        """Carrega o vector store"""
        try:
            self.vectorstore = Chroma(
                persist_directory=vectorstore_path,
                embedding_function=self.embeddings,
                collection_name="nutrition_docs"
            )
            logger.info("✓ Vector store carregado")
        except Exception as e:
            logger.warning(f"⚠️ Vector store não disponível: {e}")
    
    def expand_query(self, query: str) -> List[str]:
        """Expande query com sinônimos e variações"""
        query_lower = query.lower()
        queries = [query]  # Original
        
        # 🔥 EXPANSÕES ESPECÍFICAS
        
        # Padrão 1: Frequência de refeições
        if any(term in query_lower for term in [
            'quantas vezes', 'quantas refeições', 'frequência', 
            'vezes por dia', 'horário', 'quando comer'
        ]):
            queries.extend([
                "número de refeições por dia",
                "frequência alimentar ideal",
                "organização horário refeições",
                "regularidade alimentar",
                "comer regularmente",
                "intervalos entre refeições",
                "distribuição refeições dia"
            ])
        
        # Padrão 2: Conceitos do Guia
        elif any(term in query_lower for term in [
            'in natura', 'alimentos naturais', 'minimamente processados'
        ]):
            queries.extend([
                "alimentos in natura minimamente processados",
                "classificação alimentos processamento",
                "alimentos frescos naturais",
                "definição alimentos in natura",
                "tipos alimentos segundo processamento"
            ])
        
        # Padrão 3: Receitas
        elif any(term in query_lower for term in [
            'receita', 'como fazer', 'como preparar', 'modo de preparo'
        ]):
            # Manter atual, está funcionando (45% de score)
            ingredients = ['banana', 'aveia', 'frango', 'arroz', 'feijão']
            for ingredient in ingredients:
                if ingredient in query_lower:
                    queries.extend([
                        f"preparação {ingredient}",
                        f"receita saudável {ingredient}",
                        f"{ingredient} forma saudável"
                    ])
                    break
        
        # Padrão 4: Organização
        elif any(term in query_lower for term in [
            'organizar', 'planejar', 'rotina', 'planejamento'
        ]):
            queries.extend([
                "planejamento refeições",
                "rotina alimentar saudável",
                "organização alimentação",
                "preparação refeições antecipada",
                "meal prep brasileiro"
            ])
        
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
        return unique[:10]  # Limitar a 10 para não sobrecarregar
    
    def retrieve_context_enhanced(self, query: str, k: int = 8) -> List[Tuple[str, float, str, Dict]]:
        """
        Recuperação OTIMIZADA com query expansion e deduplicação
        """
        if self.vectorstore is None:
            logger.warning("❌ Vector store não disponível")
            return []
        
        try:
            # 🔥 PASSO 1: Expandir query
            queries = self.expand_query(query)
            
            # 🔥 PASSO 2: Buscar com TODAS as variações
            all_results = {}  # Dict para deduplicar por chunk_id
            
            for idx, query_variant in enumerate(queries):
                try:
                    # 🎯 USAR similarity_search ao invés de similarity_search_with_relevance_scores
                    # porque Chroma retorna distâncias (não scores)
                    results_with_scores = self.vectorstore.similarity_search_with_score(
                        query_variant, 
                        k=k
                    )
                    
                    for doc, distance in results_with_scores:
                        chunk_id = doc.metadata.get('chunk_id', str(hash(doc.page_content)))
                        
                        # 🔥 CONVERTER DISTÂNCIA PARA SIMILARIDADE
                        # Distância L2: quanto menor, mais similar
                        # Convertemos para score: 1 / (1 + distance)
                        # Score fica entre 0 e 1, onde 1 = idêntico
                        similarity = 1.0 / (1.0 + distance)
                        
                        # Guardar o melhor score para cada chunk
                        if chunk_id not in all_results or similarity > all_results[chunk_id][1]:
                            all_results[chunk_id] = (doc, similarity, query_variant)
                
                except Exception as e:
                    logger.warning(f"⚠️ Erro na variação '{query_variant}': {e}")
                    continue
            
            if not all_results:
                logger.warning(f"⚠️ Nenhum documento recuperado para: '{query}'")
                return []
            
            # 🔥 PASSO 3: Ordenar por score e pegar top K
            sorted_results = sorted(
                all_results.values(),
                key=lambda x: x[1],  # Ordenar por similarity
                reverse=True  # Maior score primeiro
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
            
            # Log de debug
            if formatted_results:
                scores_str = ", ".join([f"{s:.0%}" for _, s, _, _ in formatted_results])
                top_source = formatted_results[0][2].split('\\')[-1].split('/')[-1]
                top_page = formatted_results[0][3].get('page_label', '?')
                logger.info(f"✓ {len(formatted_results)} docs únicos recuperados (scores: {scores_str})")
                logger.info(f"   📄 Top: {top_source}, p.{top_page} (score: {formatted_results[0][1]:.0%})")
            
            return formatted_results
        
        except Exception as e:
            logger.error(f"❌ Erro na recuperação de contexto: {e}")
            import traceback
            traceback.print_exc()
            return []

    def evaluate_document_usage(self, query: str, context_list: List[Tuple]) -> Dict:
        """Avalia como usar documentos"""
        
        if not context_list:
            return {
                "strategy": "model_only",
                "confidence": 0.0,
                "reason": "Nenhum documento encontrado",
                "use_docs": False,
                "doc_role": "none",
                "avg_score": 0.0,
                "max_score": 0.0
            }
        
        # Calcular métricas
        scores = [score for _, score, _, _ in context_list]
        avg_score = sum(scores) / len(scores)
        max_score = max(scores)
        
        query_lower = query.lower()
        is_recipe_query = any(term in query_lower for term in [
            'receita', 'como fazer', 'como preparar', 'passo a passo'
        ])
        
        # 🔥 DECISÃO BASEADA EM SCORE
        
        if max_score >= self.very_high_threshold:
            return {
                "strategy": "docs_primary",
                "confidence": avg_score,
                "reason": f"Docs altamente relevantes (max: {max_score:.0%}, avg: {avg_score:.0%})",
                "use_docs": True,
                "doc_role": "primary_source",
                "avg_score": avg_score,
                "max_score": max_score,
                "is_recipe_query": is_recipe_query
            }
        
        elif max_score >= self.high_threshold:
            return {
                "strategy": "hybrid_enriched",
                "confidence": avg_score,
                "reason": f"Docs relevantes (max: {max_score:.0%}, avg: {avg_score:.0%}) + complemento IA",
                "use_docs": True,
                "doc_role": "important_context",
                "avg_score": avg_score,
                "max_score": max_score,
                "is_recipe_query": is_recipe_query
            }
        
        elif max_score >= self.medium_threshold:
            return {
                "strategy": "hybrid_light",
                "confidence": avg_score,
                "reason": f"Docs como contexto geral (max: {max_score:.0%}, avg: {avg_score:.0%})",
                "use_docs": True,
                "doc_role": "general_context",
                "avg_score": avg_score,
                "max_score": max_score,
                "is_recipe_query": is_recipe_query
            }
        
        else:
            return {
                "strategy": "model_only",
                "confidence": avg_score,
                "reason": f"Docs pouco relevantes (max: {max_score:.0%}, avg: {avg_score:.0%})",
                "use_docs": False,
                "doc_role": "not_relevant",
                "avg_score": avg_score,
                "max_score": max_score,
                "is_recipe_query": is_recipe_query
            }
    
    def format_source_citation(self, source: str, metadata: Dict, index: int) -> str:
        """Formata citação profissional"""
        filename = os.path.basename(source)
        name_without_ext = os.path.splitext(filename)[0]
        
        page_info = ""
        page = metadata.get("page")
        if page is not None:
            try:
                if isinstance(page, (int, float)):
                    page_display = int(page) + 1
                    page_info = f", p. {page_display}"
            except (ValueError, TypeError):
                pass
        
        citation = f"📄 **[Doc {index}]** {name_without_ext}{page_info}"
        return citation
    
    def create_sources_list(self, context_list: List[Tuple]) -> Dict[int, Dict]:
        """Cria lista estruturada de fontes"""
        sources_dict = {}
        
        for idx, (content, score, source, metadata) in enumerate(context_list, 1):
            citation = self.format_source_citation(source, metadata, idx)
            filename = os.path.basename(source)
            
            full_info = {
                "citation": citation,
                "filename": filename,
                "page": metadata.get("page"),
                "score": score,
                "source_path": source,
                "metadata": metadata,
                "content_preview": content[:200]
            }
            
            sources_dict[idx] = full_info
        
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
    
    def generate_response_with_transparency(
        self,
        query: str,
        context_list: List[Tuple],
        evaluation: Dict,
        user_context: str = ""
    ) -> Dict:
        """Gera resposta com transparência total"""
        
        # Cache
        context_str = str([(c[:50], s) for c, s, _, _ in context_list]) if context_list else "empty"
        cache_key = self._generate_cache_key(query, context_str)
        
        if config.ENABLE_CACHE and cache_key in self.response_cache:
            cached_time, cached_response = self.response_cache[cache_key]
            if time.time() - cached_time < config.CACHE_TTL:
                logger.info("✓ Resposta recuperada do cache")
                return cached_response
        
        # Extrair objetivo
        user_objective = "não especificado"
        if user_context:
            for line in user_context.split('\n'):
                if 'Objetivo:' in line:
                    user_objective = line.split('Objetivo:')[1].strip()
                    break
        
        strategy = evaluation['strategy']
        use_docs = evaluation['use_docs']
        is_recipe = evaluation.get('is_recipe_query', False)
        
        # 🔥 CONSTRUIR PROMPTS
        
        if strategy == "docs_primary":
            sources_dict = self.create_sources_list(context_list)
            
            formatted_context = "\n\n".join([
                f"**{sources_dict[i+1]['citation']}** (Relevância: {score:.0%})\n"
                f"Conteúdo:\n{content}\n"
                for i, (content, score, source, metadata) in enumerate(context_list)
            ])
            
            prompt = f"""{config.SYSTEM_PROMPT}

---

👤 PERFIL DO USUÁRIO:
{user_context}

📚 DOCUMENTOS (FONTE PRIMÁRIA - Alta Relevância):
{formatted_context}

❓ PERGUNTA DO USUÁRIO:
{query}

---

🎯 INSTRUÇÕES:

1. **Use PRINCIPALMENTE informações dos documentos**
2. **CITE cada informação**: [Doc X]
3. Personalize para: {user_objective}
4. Ao final, seção "📚 Fontes Consultadas"

EXEMPLO: "O Guia Alimentar recomenda fazer refeições regulares [Doc 1]."
"""

        elif strategy in ["hybrid_enriched", "hybrid_light"]:
            sources_dict = self.create_sources_list(context_list)
            
            preview_len = 600 if strategy == "hybrid_enriched" else 400
            
            formatted_context = "\n\n".join([
                f"**{sources_dict[i+1]['citation']}** (Relevância: {score:.0%})\n"
                f"{content[:preview_len]}...\n"
                for i, (content, score, source, metadata) in enumerate(context_list)
            ])
            
            prompt = f"""{config.SYSTEM_PROMPT}

---

👤 PERFIL DO USUÁRIO:
{user_context}

📚 DOCUMENTOS (CONTEXTO):
{formatted_context}

❓ PERGUNTA DO USUÁRIO:
{query}

---

🎯 INSTRUÇÕES:

1. **Cite documentos** para contexto: [Doc X]
2. **Complemente com IA** para detalhes: [IA Nutricional]
3. **Diferencie as fontes**
4. Personalize para: {user_objective}

EXEMPLO: "O Guia recomenda organizar a alimentação [Doc 1]. Sugiro 3 refeições principais e 2 lanches [IA Nutricional]."

⚠️ Ao final, DUAS seções:
- **📚 Documentos Consultados**
- **🤖 Complemento de IA**
"""

        else:  # model_only
            sources_dict = {}
            
            prompt = f"""{config.SYSTEM_PROMPT}

---

👤 PERFIL DO USUÁRIO:
{user_context}

📚 STATUS: Documentos locais não suficientemente relevantes.

❓ PERGUNTA: {query}

---

🎯 INSTRUÇÕES:

1. Responda com **Conhecimento Nutricional do Gemini**
2. Cite: [IA Nutricional]
3. Personalize para: {user_objective}
4. Ao final: explicar que não há documentos específicos
"""
        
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
            
            logger.info(f"🤖 Gerando resposta (estratégia: {strategy})...")
            response = self._retry_api_call(
                self.model.generate_content,
                prompt,
                generation_config=generation_config,
                safety_settings=safety_settings
            )
            
            response_text = response.text
            
            # 🔥 ADICIONAR SEÇÃO DE FONTES
            sources_list = []
            
            if use_docs and sources_dict:
                if "📚" not in response_text:
                    sources_section = "\n\n---\n\n### 📚 Fontes da Informação\n\n"
                    
                    if strategy == "docs_primary":
                        sources_section += "#### Documentos Consultados:\n"
                    else:
                        sources_section += "#### Documentos Consultados (Contexto):\n"
                    
                    for idx, info in sources_dict.items():
                        page_value = info.get('page')
                        page_display = ""
                        if page_value is not None:
                            try:
                                page_num = int(page_value) + 1
                                page_display = f" • Página {page_num}"
                            except:
                                pass
                        sources_section += f"- **[Doc {idx}]** {info['filename']}{page_display} (Relevância: {info['score']:.0%})\n"
                    
                    if strategy != "docs_primary":
                        sources_section += "\n#### 🤖 Complemento de IA:\n"
                        sources_section += "**Modelo:** Gemini (Google AI)\n"
                        sources_section += "**Base:** Literatura científica de nutrição\n\n"
                        sources_section += "**⚠️ Transparência:** Documentos fornecem contexto, detalhes específicos do modelo IA.\n"
                    
                    response_text += sources_section
                
                for idx, info in sources_dict.items():
                    page_value = info.get('page')
                    page_display = None
                    if page_value is not None:
                        try:
                            page_display = int(page_value) + 1
                        except:
                            pass
                    
                    sources_list.append({
                        "id": idx,
                        "filename": info['filename'],
                        "page": page_display,
                        "relevance": info['score'],
                        "path": info['source_path'],
                        "type": "document"
                    })
                
                if strategy != "docs_primary":
                    sources_list.append({
                        "id": "AI",
                        "filename": "Modelo Gemini",
                        "page": None,
                        "relevance": 1.0,
                        "path": "gemini",
                        "type": "ai_model"
                    })
            
            else:
                if "📚" not in response_text:
                    sources_section = "\n\n---\n\n### 📚 Fonte da Informação\n\n"
                    sources_section += "**🤖 Modelo Gemini** (Google AI)\n\n"
                    sources_section += "**⚠️ Nota:** Documentos locais não tinham informação específica.\n"
                    response_text += sources_section
                
                sources_list.append({
                    "id": "AI",
                    "filename": "Modelo Gemini",
                    "page": None,
                    "relevance": 1.0,
                    "path": "gemini",
                    "type": "ai_only"
                })
            
            avg_score = sum(score for _, score, _, _ in context_list) / len(context_list) if context_list else 0.0
            
            result = {
                "resposta": response_text,
                "fontes": sources_list,
                "fontes_formatadas": [info['citation'] for info in sources_dict.values()] if sources_dict else ["IA: Gemini"],
                "confianca": avg_score,
                "num_contextos": len(context_list),
                "tipo_busca": strategy,
                "evaluation": evaluation,
                "grounding_metadata": None
            }
            
            if config.ENABLE_CACHE:
                self.response_cache[cache_key] = (time.time(), result)
            
            docs_count = len(sources_dict) if sources_dict else 0
            logger.info(f"✓ Resposta gerada (docs: {docs_count}, fontes: {len(sources_list)})")
            return result
        
        except Exception as e:
            logger.error(f"❌ Erro ao gerar resposta: {e}")
            
            if "quota" in str(e).lower() or "429" in str(e):
                fallback_msg = "⏳ **Sistema ocupado!** Aguarde 1-2 minutos. 😊"
            else:
                fallback_msg = "❌ **Problema técnico.** Tente novamente."
            
            return {
                "resposta": fallback_msg,
                "fontes": [],
                "fontes_formatadas": [],
                "confianca": 0.0,
                "num_contextos": 0,
                "tipo_busca": "error",
                "grounding_metadata": None,
                "error": str(e)
            }
    
    def process_query_intelligent(self, query: str, user_context: str = "") -> Dict:
        """Processa query com busca otimizada"""
        logger.info(f"🔍 Processando: {query[:80]}...")
        
        # Buscar com query expansion
        context = self.retrieve_context_enhanced(query, k=5)
        
        # Avaliar estratégia
        evaluation = self.evaluate_document_usage(query, context)
        logger.info(f"📊 {evaluation['reason']}")
        
        # Gerar resposta
        response = self.generate_response_with_transparency(
            query=query,
            context_list=context,
            evaluation=evaluation,
            user_context=user_context
        )
        
        return response


def initialize_intelligent_rag_chain() -> IntelligentRAGChain:
    """Inicializa o RAG Chain otimizado"""
    return IntelligentRAGChain(
        api_key=config.GEMINI_API_KEY,
        vectorstore_path=config.VECTORSTORE_PATH
    )
