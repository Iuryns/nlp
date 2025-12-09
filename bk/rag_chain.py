# rag_chain.py
"""
Sistema RAG com Transparência Total e Citação Obrigatória
TODA informação tem fonte explícita e clara
Versão: 3.0 - Máxima transparência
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
    """
    Cadeia RAG com transparência total sobre fontes
    Maximiza uso de documentos locais e deixa claro quando usa conhecimento do modelo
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
        
        # 🔥 THRESHOLDS OTIMIZADOS PARA MÁXIMO APROVEITAMENTO
        self.very_high_threshold = 0.70  # Documentos como fonte primária (>=70%)
        self.high_threshold = 0.55       # Documentos importantes + complemento (55-70%)
        self.medium_threshold = 0.40     # Documentos como contexto geral (40-55%)
        # Abaixo de 40% = usar apenas modelo com aviso
        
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
    
    def retrieve_context(self, query: str, k: int = config.TOP_K_RESULTS) -> List[Tuple[str, float, str, Dict]]:
        """Recupera contexto relevante com metadados completos"""
        if self.vectorstore is None:
            logger.warning("❌ Vector store não disponível")
            return []
        
        try:
            results = self.vectorstore.similarity_search_with_relevance_scores(query, k=k)
            context_with_sources = []
            
            for doc, score in results:
                content = doc.page_content
                metadata = doc.metadata if hasattr(doc, 'metadata') else {}
                
                source = metadata.get("source", "Desconhecido")
                page = metadata.get("page", None)
                
                full_metadata = {
                    "source": source,
                    "page": page,
                    "total_pages": metadata.get("total_pages", None),
                    "chunk_id": metadata.get("chunk_id", None),
                }
                
                context_with_sources.append((content, score, source, full_metadata))
            
            if context_with_sources:
                scores_str = ", ".join([f"{s:.0%}" for _, s, _, _ in context_with_sources])
                logger.info(f"✓ Recuperados {len(context_with_sources)} docs (scores: {scores_str})")
            else:
                logger.info("✓ Nenhum documento recuperado")
            
            return context_with_sources
            
        except Exception as e:
            logger.error(f"❌ Erro ao recuperar contexto: {e}")
            return []
    
    def evaluate_document_usage(self, query: str, context_list: List[Tuple]) -> Dict:
        """
        Avalia COMO usar documentos
        Retorna estratégia que MAXIMIZA uso transparente de documentos
        """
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
        
        # Detectar tipo de pergunta (mas NÃO rejeitar prematuramente)
        is_recipe_query = any(term in query_lower for term in [
            'receita', 'como fazer', 'como preparar', 'passo a passo'
        ])
        
        # 🔥 DECISÃO BASEADA PURAMENTE EM SCORE (sem rejeição precoce)
        
        if max_score >= self.very_high_threshold:
            # Estratégia 1: Documentos como fonte primária (>=70%)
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
            # Estratégia 2: Documentos importantes + complemento (55-70%)
            return {
                "strategy": "hybrid_enriched",
                "confidence": avg_score,
                "reason": f"Docs relevantes (max: {max_score:.0%}) + complemento de IA",
                "use_docs": True,
                "doc_role": "important_context",
                "avg_score": avg_score,
                "max_score": max_score,
                "is_recipe_query": is_recipe_query
            }
        
        elif max_score >= self.medium_threshold:
            # Estratégia 3: Documentos como contexto geral (40-55%)
            return {
                "strategy": "hybrid_light",
                "confidence": avg_score,
                "reason": f"Docs como contexto geral (max: {max_score:.0%})",
                "use_docs": True,
                "doc_role": "general_context",
                "avg_score": avg_score,
                "max_score": max_score,
                "is_recipe_query": is_recipe_query
            }
        
        else:
            # Estratégia 4: Apenas modelo (<40%)
            return {
                "strategy": "model_only",
                "confidence": avg_score,
                "reason": f"Docs pouco relevantes (max: {max_score:.0%})",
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
                "content_preview": content[:150]  # Preview para debug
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
                    logger.warning(f"⚠️ Tentativa {attempt + 1} falhou...")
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
        """Gera resposta com transparência total sobre fontes"""
        
        # Verificar cache
        context_str = str([(c[:50], s) for c, s, _, _ in context_list]) if context_list else "empty"
        cache_key = self._generate_cache_key(query, context_str)
        
        if config.ENABLE_CACHE and cache_key in self.response_cache:
            cached_time, cached_response = self.response_cache[cache_key]
            if time.time() - cached_time < config.CACHE_TTL:
                logger.info("✓ Resposta recuperada do cache")
                return cached_response
        
        # Extrair objetivo do usuário
        user_objective = "não especificado"
        if user_context:
            for line in user_context.split('\n'):
                if 'Objetivo:' in line:
                    user_objective = line.split('Objetivo:')[1].strip()
                    break
        
        strategy = evaluation['strategy']
        use_docs = evaluation['use_docs']
        doc_role = evaluation['doc_role']
        is_recipe = evaluation.get('is_recipe_query', False)
        
        # 🔥 CONSTRUIR PROMPTS COM TRANSPARÊNCIA TOTAL
        
        if strategy == "docs_primary":
            # ESTRATÉGIA 1: Documentos como fonte primária (>=70% relevância)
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

📚 DOCUMENTOS (FONTE PRIMÁRIA - Alta Relevância ≥70%):
{formatted_context}

❓ PERGUNTA DO USUÁRIO:
{query}

---

🎯 INSTRUÇÕES DE CITAÇÃO RIGOROSA:

1. **Use PRINCIPALMENTE informações dos documentos acima**
2. **CITE cada informação**: [Doc X]
3. Personalize para: {user_objective}
4. Use markdown para formatação
5. Ao final, seção "📚 Fontes Consultadas"

⚠️ IMPORTANTE: 
- Documentos são FONTE PRIMÁRIA - cite extensivamente!
- Cada afirmação deve ter [Doc X]
- Se complementar com conhecimento geral, indique claramente

EXEMPLO DE CITAÇÃO:
"Os cereais são base da alimentação brasileira [Doc 1]. A aveia é rica em fibras [Doc 2]."
"""

        elif strategy == "hybrid_enriched":
            # ESTRATÉGIA 2: Documentos importantes + IA (55-70% relevância)
            sources_dict = self.create_sources_list(context_list)
            
            formatted_context = "\n\n".join([
                f"**{sources_dict[i+1]['citation']}** (Relevância: {score:.0%})\n"
                f"{content[:500]}...\n"
                for i, (content, score, source, metadata) in enumerate(context_list)
            ])
            
            recipe_instruction = ""
            if is_recipe:
                recipe_instruction = """
⚠️ ATENÇÃO ESPECIAL PARA RECEITAS:
- Documentos fornecem PRINCÍPIOS ALIMENTARES gerais
- Use esses princípios para EMBASAR a receita
- CRIE a receita específica com conhecimento nutricional
- Deixe CLARO: princípios = [Doc X], receita específica = [IA Nutricional]
"""
            
            prompt = f"""{config.SYSTEM_PROMPT}

---

👤 PERFIL DO USUÁRIO:
{user_context}

📚 DOCUMENTOS (CONTEXTO IMPORTANTE - Relevância 55-70%):
{formatted_context}

❓ PERGUNTA DO USUÁRIO:
{query}

---

🎯 INSTRUÇÕES DE RESPOSTA HÍBRIDA TRANSPARENTE:

1. **Cite documentos** para contexto e princípios gerais: [Doc X]
2. **Complemente com IA** para detalhes específicos: [IA Nutricional]
3. **Diferencie claramente** as fontes em cada afirmação
4. Personalize para: {user_objective}
5. Use markdown para formatação

{recipe_instruction}

📋 EXEMPLOS DE CITAÇÃO CORRETA:

Para contexto geral:
"O Guia Alimentar recomenda reduzir açúcar [Doc 1]. Para substituir, use tâmaras ou banana madura [IA Nutricional]."

Para receitas:
"Cereais integrais são base da alimentação saudável [Doc 1]. Ingredientes do bolo: 2 xícaras de aveia, 3 bananas maduras, ... [IA Nutricional]."

⚠️ Ao final, DUAS seções de fontes:
- **📚 Documentos Consultados** (com [Doc X])
- **🤖 Complemento de IA** (explicar o que veio do modelo)
"""

        elif strategy == "hybrid_light":
            # ESTRATÉGIA 3: Documentos como contexto geral (40-55% relevância)
            sources_dict = self.create_sources_list(context_list)
            
            formatted_context = "\n\n".join([
                f"**{sources_dict[i+1]['citation']}** (Relevância: {score:.0%})\n"
                f"{content[:300]}...\n"
                for i, (content, score, source, metadata) in enumerate(context_list)
            ])
            
            prompt = f"""{config.SYSTEM_PROMPT}

---

👤 PERFIL DO USUÁRIO:
{user_context}

📚 DOCUMENTOS (CONTEXTO GERAL - Relevância 40-55%):
{formatted_context}

❓ PERGUNTA DO USUÁRIO:
{query}

---

🎯 INSTRUÇÕES DE RESPOSTA COM TRANSPARÊNCIA:

1. **Documentos fornecem CONTEXTO GERAL** sobre alimentação saudável
2. **Use IA para resposta específica** à pergunta
3. **Cite ambas as fontes claramente**:
   - Contexto geral: [Doc X]
   - Informação específica: [IA Nutricional]
4. Personalize para: {user_objective}

📋 EXEMPLO:
"Alimentação equilibrada é essencial [Doc 1]. Para sua meta de {user_objective}, recomendo 4-5 refeições por dia com proteínas e fibras [IA Nutricional]."

⚠️ Ao final, explicar claramente:
- O que veio dos documentos (contexto)
- O que foi gerado pela IA (informação específica)
"""

        else:  # model_only
            # ESTRATÉGIA 4: Apenas modelo IA (<40% relevância)
            sources_dict = {}
            
            prompt = f"""{config.SYSTEM_PROMPT}

---

👤 PERFIL DO USUÁRIO:
{user_context}

📚 STATUS DOS DOCUMENTOS:
Documentos locais não suficientemente relevantes (relevância <40%).

❓ PERGUNTA DO USUÁRIO:
{query}

---

🎯 INSTRUÇÕES DE RESPOSTA COM MODELO IA:

1. **Responda usando conhecimento nutricional do modelo Gemini**
2. **Cite claramente**: [IA Nutricional] ou [Modelo Gemini]
3. **Seja transparente**: indique que não há documento específico
4. Personalize para: {user_objective}
5. Use markdown para formatação

📋 FORMATO DE CITAÇÃO:
"Recomenda-se 2L de água por dia para um adulto [IA Nutricional]. Para perda de peso, priorize proteínas magras [Modelo Gemini]."

⚠️ Ao final, seção explicativa OBRIGATÓRIA:

### 📚 Fonte da Informação

**🤖 Resposta gerada por:** Modelo de IA Gemini (Google)

**📖 Base do conhecimento:**
- Literatura científica de nutrição
- Guias alimentares e estudos
- Práticas estabelecidas de alimentação saudável

**⚠️ Importante:**
- NÃO há documentos locais específicos sobre este tópico
- Baseado em conhecimento geral de nutrição
- Para orientação personalizada, consulte nutricionista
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
            
            # 🔥 ADICIONAR SEÇÃO DE FONTES COM TRANSPARÊNCIA TOTAL
            
            sources_list = []
            
            if use_docs and sources_dict:
                # Documentos foram usados - adicionar seção detalhada
                if "📚" not in response_text and "Fontes" not in response_text:
                    sources_section = "\n\n---\n\n"
                    
                    if strategy == "docs_primary":
                        # Fonte primária - apenas documentos
                        sources_section += "### 📚 Fontes Consultadas\n\n"
                        
                        for idx, info in sources_dict.items():
                            page_value = info.get('page')
                            page_display = ""
                            if page_value is not None:
                                try:
                                    if isinstance(page_value, (int, float)):
                                        page_num = int(page_value) + 1
                                        page_display = f" • Página {page_num}"
                                except:
                                    pass
                            sources_section += f"- **[Doc {idx}]** {info['filename']}{page_display} (Relevância: {info['score']:.0%})\n"
                        
                        sources_section += "\n💡 **Tipo de resposta:** Baseada principalmente nos documentos locais\n"
                    
                    else:
                        # Híbrido - documentos + IA
                        sources_section += "### 📚 Fontes da Informação\n\n"
                        sources_section += "#### Documentos Consultados:\n"
                        
                        for idx, info in sources_dict.items():
                            page_value = info.get('page')
                            page_display = ""
                            if page_value is not None:
                                try:
                                    if isinstance(page_value, (int, float)):
                                        page_num = int(page_value) + 1
                                        page_display = f" • Página {page_num}"
                                except:
                                    pass
                            sources_section += f"- **[Doc {idx}]** {info['filename']}{page_display} (Relevância: {info['score']:.0%})\n"
                        
                        # Explicação detalhada da IA
                        sources_section += "\n#### 🤖 Complemento de Inteligência Artificial:\n\n"
                        sources_section += "**Modelo usado:** Gemini (Google AI)\n\n"
                        sources_section += "**O que foi usado do modelo:**\n"
                        
                        if is_recipe:
                            sources_section += "- ✅ Receita específica (ingredientes, medidas, modo de preparo)\n"
                            sources_section += "- ✅ Valores nutricionais aproximados\n"
                            sources_section += "- ✅ Dicas de preparo e substituições\n"
                        else:
                            sources_section += "- ✅ Informações específicas não presentes nos documentos\n"
                            sources_section += "- ✅ Detalhes práticos e aplicáveis\n"
                            sources_section += "- ✅ Personalização para seu objetivo\n"
                        
                        sources_section += "\n**Base do conhecimento da IA:**\n"
                        sources_section += "- 📖 Literatura científica de nutrição e saúde\n"
                        sources_section += "- 📚 Guias alimentares nacionais e internacionais\n"
                        sources_section += "- 🔬 Estudos e pesquisas em nutrição\n"
                        sources_section += "- 👨‍🍳 Práticas culinárias saudáveis estabelecidas\n"
                        
                        sources_section += "\n**⚠️ Transparência:**\n"
                        if is_recipe:
                            sources_section += "- Documentos forneceram **princípios gerais** de alimentação saudável\n"
                            sources_section += "- Receita específica foi **criada pela IA** com base nesses princípios\n"
                        else:
                            sources_section += "- Documentos forneceram **contexto geral**\n"
                            sources_section += "- Informações específicas vieram do **conhecimento do modelo**\n"
                        sources_section += "- Para orientação personalizada, consulte um **nutricionista registrado**\n"
                    
                    response_text += sources_section
                
                # Lista estruturada para metadata
                for idx, info in sources_dict.items():
                    page_value = info.get('page')
                    page_display = None
                    if page_value is not None:
                        try:
                            if isinstance(page_value, (int, float)):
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
                
                # Adicionar IA se híbrido
                if strategy != "docs_primary":
                    sources_list.append({
                        "id": "AI",
                        "filename": "Modelo Gemini (Google AI)",
                        "page": None,
                        "relevance": 1.0,
                        "path": "gemini_knowledge_base",
                        "type": "ai_model"
                    })
            
            else:
                # Apenas modelo - adicionar explicação completa
                if "📚" not in response_text and "Fonte" not in response_text:
                    sources_section = "\n\n---\n\n### 📚 Fonte da Informação\n\n"
                    sources_section += "**🤖 Resposta gerada por:** Modelo de IA Gemini (Google)\n\n"
                    
                    sources_section += "**📖 Base do conhecimento:**\n"
                    sources_section += "- Literatura científica de nutrição e alimentação saudável\n"
                    sources_section += "- Guias alimentares nacionais (Brasil, EUA, OMS) e internacionais\n"
                    sources_section += "- Estudos e pesquisas científicas em nutrição\n"
                    sources_section += "- Práticas estabelecidas de alimentação saudável e culinária\n"
                    
                    sources_section += "\n**⚠️ Importante saber:**\n"
                    sources_section += f"- Esta resposta **NÃO vem dos documentos locais**\n"
                    sources_section += f"- Documentos locais não tinham informação específica sobre: \"{query}\"\n"
                    sources_section += f"- Baseada em **conhecimento geral** do modelo de IA\n"
                    sources_section += f"- Para orientação nutricional personalizada, **consulte um nutricionista registrado**\n"
                    
                    response_text += sources_section
                
                sources_list.append({
                    "id": "AI",
                    "filename": "Modelo Gemini - Conhecimento Geral de Nutrição",
                    "page": None,
                    "relevance": 1.0,
                    "path": "gemini_general_knowledge",
                    "type": "ai_model_only"
                })
            
            avg_score = sum(score for _, score, _, _ in context_list) / len(context_list) if context_list else 0.0
            
            result = {
                "resposta": response_text,
                "fontes": sources_list,
                "fontes_formatadas": [info['citation'] for info in sources_dict.values()] if sources_dict else ["IA: Modelo Gemini"],
                "confianca": avg_score,
                "num_contextos": len(context_list),
                "tipo_busca": strategy,
                "evaluation": evaluation,
                "grounding_metadata": None
            }
            
            if config.ENABLE_CACHE:
                self.response_cache[cache_key] = (time.time(), result)
            
            docs_count = len(sources_dict) if sources_dict else 0
            logger.info(f"✓ Resposta gerada (estratégia: {strategy}, docs: {docs_count}, fontes: {len(sources_list)})")
            return result
        
        except Exception as e:
            logger.error(f"❌ Erro ao gerar resposta: {e}")
            
            error_str = str(e)
            
            if "quota" in error_str.lower() or "429" in error_str:
                fallback_msg = "⏳ **Sistema temporariamente ocupado!** Aguarde 1-2 minutos e tente novamente. 😊"
            else:
                fallback_msg = f"❌ **Problema técnico.** Tente reformular sua pergunta ou aguarde um momento."
            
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
        """
        Processa query com transparência total
        Maximiza uso de documentos e deixa claro origem de cada informação
        """
        logger.info(f"🔍 Processando: {query[:80]}...")
        
        # Buscar contexto
        context = self.retrieve_context(query, k=config.TOP_K_RESULTS)
        
        # Avaliar estratégia de uso
        evaluation = self.evaluate_document_usage(query, context)
        logger.info(f"📊 Estratégia: {evaluation['strategy']} | {evaluation['reason']}")
        
        # Gerar resposta com transparência total
        response = self.generate_response_with_transparency(
            query=query,
            context_list=context,
            evaluation=evaluation,
            user_context=user_context
        )
        
        return response


def initialize_intelligent_rag_chain() -> IntelligentRAGChain:
    """Inicializa o RAG Chain inteligente com transparência total"""
    return IntelligentRAGChain(
        api_key=config.GEMINI_API_KEY,
        vectorstore_path=config.VECTORSTORE_PATH
    )
