# rag_chain.py
"""
RAG Chain Grounded-Only com API Direta do Gemini
Versão TCC: 3.4 - Final Otimizado
"""

import logging
from typing import List, Dict, Optional, Tuple
from datetime import datetime
import google.generativeai as genai

from langchain_community.vectorstores import Chroma
from langchain_core.documents import Document

import config
from embeddings_manager import get_embeddings
from citation_validator import CitationValidator

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class GroundedRAGChain:
    """
    RAG Chain com modo Grounded-Only
    
    Características:
    - Recuperação baseada em evidência científica
    - Validação obrigatória de citações
    - Abstenção controlada quando evidência insuficiente
    - Rastreabilidade completa de fontes
    - API direta do Gemini (sem LangChain wrapper)
    """
    
    def __init__(self, api_key: str, vectorstore_path: str = "./vectorstore"):
        """
        Inicializa RAG Chain grounded
        
        Args:
            api_key: Chave da API Gemini
            vectorstore_path: Caminho do vector store
        """
        self.api_key = api_key
        self.vectorstore_path = vectorstore_path
        
        # Inicializar componentes
        self.embeddings = get_embeddings()
        self.vectorstore = self._load_vectorstore()
        self.llm = self._initialize_llm()
        self.citation_validator = CitationValidator()
        
        logger.info(f"✓ GroundedRAGChain inicializado (Modelo: {config.MODEL_NAME})")
        logger.info("✓ Modo: GROUNDED-ONLY (abstenção ativada)")
    
    def _load_vectorstore(self) -> Chroma:
        """Carrega vector store"""
        try:
            vectorstore = Chroma(
                persist_directory=self.vectorstore_path,
                embedding_function=self.embeddings,
                collection_name="nutrition_docs_curated"
            )
            logger.info("✓ Vector store carregado")
            return vectorstore
        
        except Exception as e:
            logger.error(f"❌ Erro ao carregar vector store: {e}")
            raise
    
    def _initialize_llm(self):
        """Inicializa modelo Gemini usando API direta"""
        try:
            genai.configure(api_key=self.api_key)
            
            # Configurar modelo
            generation_config = {
                "temperature": config.TEMPERATURE,
                "max_output_tokens": config.MAX_TOKENS,
            }
            
            model = genai.GenerativeModel(
                model_name=config.MODEL_NAME,
                generation_config=generation_config
            )
            
            logger.info(f"✓ LLM inicializado: {config.MODEL_NAME} (API direta)")
            return model
        
        except Exception as e:
            logger.error(f"❌ Erro ao inicializar LLM: {e}")
            raise
    
    def _retrieve_documents(self, query: str, k: int = None) -> List[Document]:
        """
        Recupera documentos com busca híbrida melhorada
        
        Args:
            query: Query do usuário
            k: Número de documentos (usa config.TOP_K_RESULTS se None)
        
        Returns:
            Lista de documentos recuperados com scores
        """
        if k is None:
            k = config.TOP_K_RESULTS
        
        try:
            logger.info(f"🔍 Buscando {k} documentos para: '{query[:50]}...'")
            
            # Busca com score
            results_with_scores = self.vectorstore.similarity_search_with_score(
                query,
                k=k
            )
            
            # Adicionar score aos metadados
            documents = []
            for doc, score in results_with_scores:
                # Chroma retorna distância (menor = melhor)
                # Converter para similaridade (maior = melhor)
                similarity = 1.0 / (1.0 + score)
                doc.metadata['_score'] = similarity
                doc.metadata['_distance'] = score
                documents.append(doc)
            
            if documents:
                logger.info(f"✓ {len(documents)} documentos recuperados")
                
                # Log dos top 3
                for i, doc in enumerate(documents[:3], 1):
                    title = doc.metadata.get('title', 'Sem título')
                    sim = doc.metadata.get('_score', 0)
                    evid = doc.metadata.get('evidence_level', '?')
                    logger.info(f"   {i}. {title[:50]} (sim: {sim:.2f}, evid: {evid})")
            else:
                logger.warning("⚠️ Nenhum documento recuperado")
            
            return documents
        
        except Exception as e:
            logger.error(f"❌ Erro ao recuperar documentos: {e}")
            return []
    
    def _evaluate_retrieval(
        self,
        docs: List[Document],
        query: str
    ) -> Dict:
        """
        Avalia qualidade dos documentos recuperados (OTIMIZADO)
        
        Critérios mais permissivos:
        1. Similaridade semântica (peso 40%)
        2. Score de evidência científica (peso 60%)
        3. Número de documentos recuperados
        4. Múltiplos critérios de aprovação
        
        Returns:
            Dict com decisão (use/abstain) e métricas
        """
        if not docs:
            return {
                'decision': 'abstain',
                'reason': 'Nenhum documento recuperado',
                'confidence': 0.0,
                'avg_similarity': 0.0,
                'max_similarity': 0.0,
                'avg_evidence': 0.0,
                'num_docs': 0
            }
        
        # Extrair scores de similaridade e evidência
        similarities = []
        evidence_scores = []
        
        for doc in docs:
            # Score de similaridade
            sim_score = doc.metadata.get('_score', None)
            if sim_score is not None:
                similarities.append(sim_score)
            
            # Score de evidência
            evid_score = doc.metadata.get('evidence_score', 0.4)
            evidence_scores.append(evid_score)
        
        # Se não há scores de similaridade, usar heurística baseada em keywords
        if not similarities:
            query_lower = query.lower()
            for doc in docs:
                content_lower = doc.page_content.lower()
                query_words = set(query_lower.split())
                content_words = set(content_lower.split())
                overlap = len(query_words & content_words)
                sim_estimate = min(overlap / max(len(query_words), 1), 1.0)
                similarities.append(sim_estimate)
        
        # Calcular métricas
        avg_similarity = sum(similarities) / len(similarities) if similarities else 0.0
        max_similarity = max(similarities) if similarities else 0.0
        avg_evidence = sum(evidence_scores) / len(evidence_scores) if evidence_scores else 0.0
        
        # Nova fórmula de confidence (mais peso na evidência)
        confidence = (avg_similarity * 0.4) + (avg_evidence * 0.6)
        
        # Nova lógica de decisão (múltiplos critérios, mais permissiva)
        
        # Critério 1: Confidence acima do threshold
        if confidence >= config.ABSTENTION_THRESHOLD:
            decision = 'use'
            reason = f"Confiança suficiente (conf: {confidence:.0%})"
        
        # Critério 2: Alta evidência científica
        elif avg_evidence >= 0.7 and max_similarity >= 0.20:
            decision = 'use'
            reason = f"Alta evidência científica (evid: {avg_evidence:.0%})"
        
        # Critério 3: Boa similaridade
        elif max_similarity >= 0.35 and avg_evidence >= 0.4:
            decision = 'use'
            reason = f"Boa correspondência semântica (sim: {max_similarity:.0%})"
        
        # Critério 4: Múltiplas fontes
        elif len(docs) >= 3 and avg_evidence >= 0.5:
            decision = 'use'
            reason = f"Múltiplas fontes com evidência razoável"
        
        # Critério 5: Documento único muito relevante
        elif len(docs) >= 1 and max_similarity >= 0.45:
            decision = 'use'
            reason = f"Documento altamente relevante encontrado"
        
        else:
            decision = 'abstain'
            reason = f"Evidência insuficiente (sim: {avg_similarity:.0%}, evid: {avg_evidence:.0%})"
        
        logger.info(
            f"📊 Avaliação: {decision.upper()} - {reason} "
            f"(docs: {len(docs)}, sim_avg: {avg_similarity:.2f}, "
            f"sim_max: {max_similarity:.2f}, evid: {avg_evidence:.2f})"
        )
        
        return {
            'decision': decision,
            'reason': reason,
            'confidence': confidence,
            'avg_similarity': avg_similarity,
            'max_similarity': max_similarity,
            'avg_evidence': avg_evidence,
            'num_docs': len(docs)
        }
    
    def _format_context(self, docs: List[Document]) -> Tuple[str, List[Dict]]:
        """
        Formata documentos para contexto do prompt
        
        Args:
            docs: Lista de documentos recuperados
        
        Returns:
            Tupla (contexto_formatado, lista_de_fontes)
        """
        formatted_chunks = []
        sources = []
        
        for i, doc in enumerate(docs, 1):
            # Extrair metadados
            title = doc.metadata.get('title', 'Documento sem título')
            evidence_level = doc.metadata.get('evidence_level', '?')
            authority = doc.metadata.get('authority', 'Não especificado')
            page = doc.metadata.get('page', None)
            source_type = doc.metadata.get('source_type', 'Não especificado')
            
            # Formatar chunk
            page_info = f" (página {page})" if page else ""
            
            chunk_text = f"""
[Doc {i}] - {title}{page_info}
Nível de Evidência: {evidence_level}
Autoridade: {authority}
Tipo: {source_type}

Conteúdo:
{doc.page_content}
"""
            formatted_chunks.append(chunk_text)
            
            # Adicionar à lista de fontes
            sources.append({
                'id': i,
                'title': title,
                'evidence_level': evidence_level,
                'authority': authority,
                'page': page,
                'source_type': source_type,
                'relevance': doc.metadata.get('_score', 0),
                'filename': doc.metadata.get('filename', 'N/A')
            })
        
        # Juntar todos os chunks
        formatted_context = "\n".join(formatted_chunks)
        
        return formatted_context, sources
    
    def _generate_grounded_response(
        self,
        query: str,
        context: str,
        user_context: str = ""
    ) -> str:
        """
        Gera resposta usando API direta do Gemini
        
        Args:
            query: Pergunta do usuário
            context: Contexto dos documentos
            user_context: Informações do perfil do usuário
        
        Returns:
            Resposta gerada
        """
        try:
            # Montar prompt grounded
            prompt = config.GROUNDED_RESPONSE_TEMPLATE.format(
                system_prompt=config.SYSTEM_PROMPT_GROUNDED,
                formatted_context=context,
                query=query,
                user_context=user_context
            )
            
            logger.info("🤖 Gerando resposta grounded...")
            
            # Gerar resposta com API direta
            response = self.llm.generate_content(prompt)
            
            # Extrair texto
            answer = response.text
            
            logger.info(f"✓ Resposta gerada ({len(answer)} caracteres)")
            
            return answer
        
        except Exception as e:
            logger.error(f"❌ Erro ao gerar resposta: {e}")
            raise
    
    def _generate_abstention_response(
        self,
        query: str,
        reason: str
    ) -> str:
        """
        Gera resposta de abstenção controlada
        
        Args:
            query: Pergunta do usuário
            reason: Motivo da abstenção
        
        Returns:
            Mensagem de abstenção formatada
        """
        # Obter resumo do corpus disponível
        from document_curator import get_document_curator
        curator = get_document_curator()
        
        # Agrupar documentos por área
        approved = curator.get_approved_files()
        docs_by_area = {}
        
        for filename in approved:
            metadata = curator.get_metadata(filename)
            if metadata:
                area = metadata.get('area', 'Outros')
                title = metadata.get('title', filename)
                
                if area not in docs_by_area:
                    docs_by_area[area] = []
                docs_by_area[area].append(title)
        
        # Formatar resumo
        corpus_summary = ""
        area_names = {
            'nutrição_geral': 'Nutrição Geral',
            'nutrição_esportiva': 'Nutrição Esportiva',
            'nutrição_clínica': 'Nutrição Clínica',
            'educação_alimentar_nutricional': 'Educação Alimentar Nutricional'
        }
        
        for area, titles in docs_by_area.items():
            area_name = area_names.get(area, area.replace('_', ' ').title())
            corpus_summary += f"\n**{area_name}:**\n"
            for title in titles:
                corpus_summary += f"  • {title}\n"
        
        # Usar template de abstenção
        abstention_message = config.ABSTENTION_MESSAGES['low_relevance'].format(
            corpus_summary=corpus_summary.strip()
        )
        
        logger.info(f"🚫 Abstenção controlada: {reason}")
        
        return abstention_message
    
    def process_query_grounded(
        self,
        query: str,
        user_context: str = "",
        k: int = None
    ) -> Dict:
        """
        Processa query no modo grounded-only
        
        Pipeline:
        1. Recuperar documentos relevantes
        2. Avaliar qualidade da evidência
        3a. Se suficiente: Gerar resposta fundamentada
        3b. Se insuficiente: Abstenção controlada
        4. Validar citações (se gerou resposta)
        
        Args:
            query: Pergunta do usuário
            user_context: Contexto do perfil do usuário
            k: Número de documentos a recuperar
        
        Returns:
            Dict com resposta, fontes, métricas e validação
        """
        logger.info(f"📥 Query recebida: '{query}'")
        
        # 1. Recuperar documentos
        retrieved_docs = self._retrieve_documents(query, k=k)
        
        # 2. Avaliar qualidade
        evaluation = self._evaluate_retrieval(retrieved_docs, query)
        
        # 3. Decidir: gerar ou abster
        if evaluation['decision'] == 'use':
            # 3a. Gerar resposta grounded
            formatted_context, sources = self._format_context(retrieved_docs)
            
            response = self._generate_grounded_response(
                query=query,
                context=formatted_context,
                user_context=user_context
            )
            
            # 4. Validar citações
            validation_dict = None
            if config.ENABLE_CITATION_VALIDATION:
                try:
                    validation_result = self.citation_validator.validate_response(
                        response_text=response,
                        retrieved_docs=retrieved_docs
                    )
                    
                    # 🔥 CONVERTER OBJETO PARA DICT
                    if validation_result:
                        validation_dict = {
                            'is_valid': getattr(validation_result, 'is_valid', False),
                            'grounding_score': getattr(validation_result, 'grounding_score', 0.0),
                            'citation_coverage': getattr(validation_result, 'citation_coverage', 0.0),
                            'total_citations': getattr(validation_result, 'total_citations', 0),
                            'valid_citations': getattr(validation_result, 'valid_citations', 0),
                            'missing_citations': getattr(validation_result, 'missing_citations', []),
                            'hallucinated_citations': getattr(validation_result, 'hallucinated_citations', [])
                        }
                        
                        logger.info(
                            f"✓ Validação: {'✅ VÁLIDO' if validation_dict['is_valid'] else '⚠️ COM RESSALVAS'} "
                            f"(score: {validation_dict['grounding_score']:.2f}, "
                            f"coverage: {validation_dict['citation_coverage']:.0%})"
                        )
                
                except Exception as e:
                    logger.error(f"❌ Erro ao validar citações: {e}")
                    import traceback
                    traceback.print_exc()
                    validation_dict = None
            
            return {
                "resposta": response,
                "fontes": sources,
                "confianca": evaluation['confidence'],
                "tipo_busca": "grounded",
                "num_contextos": len(retrieved_docs),
                "evaluation": evaluation,
                "validation": validation_dict,
                "grounding_score": validation_dict.get('grounding_score', 0) if validation_dict else 0
            }
        
        else:
            # 3b. Abstenção controlada
            abstention_response = self._generate_abstention_response(
                query=query,
                reason=evaluation['reason']
            )
            
            return {
                "resposta": abstention_response,
                "fontes": [],
                "confianca": evaluation['confidence'],
                "tipo_busca": "abstention",
                "num_contextos": len(retrieved_docs),
                "evaluation": evaluation,
                "validation": None,
                "grounding_score": 0.0
            }
    
    def get_stats(self) -> Dict:
        """
        Retorna estatísticas do RAG Chain
        
        Returns:
            Dict com estatísticas
        """
        try:
            collection = self.vectorstore._collection
            total_docs = collection.count()
            
            return {
                'total_documents': total_docs,
                'model': config.MODEL_NAME,
                'temperature': config.TEMPERATURE,
                'top_k': config.TOP_K_RESULTS,
                'similarity_threshold': config.SIMILARITY_THRESHOLD,
                'abstention_threshold': config.ABSTENTION_THRESHOLD,
                'citation_validation': config.ENABLE_CITATION_VALIDATION
            }
        
        except Exception as e:
            logger.error(f"Erro ao obter estatísticas: {e}")
            return {}

# ============================================================================
# FUNÇÕES AUXILIARES
# ============================================================================

def initialize_grounded_rag_chain() -> GroundedRAGChain:
    """
    Inicializa RAG Chain com configurações padrão
    
    Returns:
        Instância de GroundedRAGChain
    """
    logger.info("🚀 Inicializando GroundedRAGChain...")
    
    if not config.GEMINI_API_KEY:
        logger.error("❌ GEMINI_API_KEY não configurada")
        raise ValueError("GEMINI_API_KEY não encontrada no arquivo .env")
    
    chain = GroundedRAGChain(
        api_key=config.GEMINI_API_KEY,
        vectorstore_path=config.VECTORSTORE_PATH
    )
    
    return chain

# ============================================================================
# TESTE STANDALONE
# ============================================================================

if __name__ == "__main__":
    """Teste do RAG Chain"""
    print("=" * 80)
    print("🧪 TESTE DO GROUNDED RAG CHAIN")
    print("=" * 80)
    
    try:
        # Inicializar
        chain = initialize_grounded_rag_chain()
        
        # Estatísticas
        stats = chain.get_stats()
        print(f"\n📊 Estatísticas:")
        for key, value in stats.items():
            print(f"   {key}: {value}")
        
        # Teste de query
        test_query = "Quais são os benefícios de uma alimentação saudável?"
        print(f"\n❓ Query de teste: '{test_query}'")
        
        result = chain.process_query_grounded(test_query)
        
        print(f"\n📄 Resposta:")
        print(result['resposta'][:500] + "...")
        print(f"\n📚 Fontes: {len(result['fontes'])}")
        print(f"🎯 Confiança: {result['confianca']:.0%}")
        print(f"🔍 Tipo: {result['tipo_busca']}")
        
        if result.get('validation'):
            print(f"\n✓ Validação:")
            print(f"   Valid: {result['validation']['is_valid']}")
            print(f"   Score: {result['validation']['grounding_score']:.2f}")
            print(f"   Coverage: {result['validation']['citation_coverage']:.0%}")
        
        print("\n✅ Teste concluído!")
    
    except Exception as e:
        print(f"\n❌ Erro no teste: {e}")
        import traceback
        traceback.print_exc()
