# document_manager.py
"""
Módulo de Gerenciamento de Documentos para RAG Grounded-Only
Integrado com sistema de curadoria científica
Versão TCC: 3.2 - Sanitização de metadados para Chroma
"""

import os
import logging
import time
import gc
import json
from pathlib import Path
from typing import List, Optional
from datetime import datetime

from langchain_community.document_loaders import PyPDFLoader, TextLoader, DirectoryLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import Chroma
from langchain_core.documents import Document

import config
from embeddings_manager import get_embeddings
from document_curator import get_document_curator

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DocumentManager:
    """
    Gerenciador de documentos com curadoria científica
    
    Responsabilidades:
    - Carregar APENAS documentos aprovados na lista de curadoria
    - Enriquecer chunks com metadados de evidência científica
    - Criar e gerenciar vector store com hierarquia de autoridade
    - Garantir rastreabilidade completa do corpus
    """
    
    def __init__(self, api_key: str, vectorstore_path: str = "./vectorstore"):
        """
        Inicializa gerenciador de documentos
        
        Args:
            api_key: Chave da API Gemini
            vectorstore_path: Caminho para salvar o vector store
        """
        self.api_key = api_key
        self.vectorstore_path = vectorstore_path
        self.vectorstore = None
        self.documents_metadata = []
        
        # 🆕 Integração com curador
        self.curator = get_document_curator()
        
        # Criar diretório se não existir
        Path(self.vectorstore_path).mkdir(parents=True, exist_ok=True)
        
        # Usar singleton de embeddings
        try:
            self.embeddings = get_embeddings()
            logger.info("✓ Embeddings obtidos do manager singleton")
        except Exception as e:
            logger.error(f"❌ Erro ao obter embeddings: {e}")
            raise
        
        logger.info("✓ DocumentManager inicializado (modo curado)")
    
    def load_documents_from_directory(
        self, 
        directory: str, 
        validate_curation: bool = True
    ) -> List[Document]:
        """
        Carrega APENAS documentos curados e aprovados
        
        Args:
            directory: Caminho do diretório com documentos
            validate_curation: Se True, valida contra lista curada (padrão: True)
        
        Returns:
            Lista de documentos carregados com metadata enriquecida
        """
        logger.info(f"📂 Carregando documentos curados de: {directory}")
        documents = []
        
        # Validar diretório
        if not os.path.exists(directory):
            logger.error(f"❌ Diretório não encontrado: {directory}")
            return documents
        
        # 🆕 Obter lista de arquivos aprovados
        if validate_curation:
            approved_files = self.curator.get_approved_files()
            
            if not approved_files:
                logger.warning("⚠️ Nenhum documento curado encontrado!")
                logger.info("💡 Execute: python scripts/auto_curate.py --mode ASSISTED")
                return documents
            
            logger.info(f"📋 {len(approved_files)} documentos aprovados na lista de curadoria")
        
        # Carregar PDFs
        try:
            pdf_loader = DirectoryLoader(
                directory,
                glob="**/*.pdf",
                loader_cls=PyPDFLoader,
                show_progress=True,
                use_multithreading=True
            )
            
            all_pdfs = pdf_loader.load()
            
            # 🆕 Filtrar apenas aprovados e enriquecer metadata
            if validate_curation:
                approved_pdfs = []
                skipped_count = 0
                
                for doc in all_pdfs:
                    filename = os.path.basename(doc.metadata.get('source', ''))
                    
                    if self.curator.is_approved(filename):
                        # 🆕 Enriquecer com metadata de curadoria
                        curated_metadata = self.curator.get_metadata(filename)
                        
                        if curated_metadata:
                            doc.metadata.update(curated_metadata)
                            approved_pdfs.append(doc)
                            
                            logger.info(
                                f"  ✓ {filename} "
                                f"(Evidência: {curated_metadata['evidence_level']}, "
                                f"Score: {curated_metadata['evidence_score']:.1f})"
                            )
                    else:
                        skipped_count += 1
                        logger.warning(f"  ⚠️ {filename} NÃO está na lista curada - IGNORADO")
                
                documents.extend(approved_pdfs)
                
                logger.info(f"✓ {len(approved_pdfs)}/{len(all_pdfs)} PDFs aprovados carregados")
                
                if skipped_count > 0:
                    logger.warning(f"⚠️ {skipped_count} PDFs ignorados (não curados)")
                    logger.info(f"💡 Para curá-los: python scripts/auto_curate.py")
            else:
                # Modo sem validação (não recomendado para TCC)
                documents.extend(all_pdfs)
                logger.warning(f"⚠️ {len(all_pdfs)} documentos carregados SEM validação de curadoria")
                logger.warning("⚠️ ESTE MODO NÃO É RECOMENDADO PARA TCC!")
        
        except Exception as e:
            logger.error(f"❌ Erro ao carregar PDFs: {e}")
            import traceback
            traceback.print_exc()
        
        # Adicionar metadata de carregamento
        for doc in documents:
            if 'load_timestamp' not in doc.metadata:
                doc.metadata['load_timestamp'] = datetime.now().isoformat()
        
        logger.info(f"📊 Total de documentos curados carregados: {len(documents)}")
        
        if len(documents) == 0:
            logger.error("❌ NENHUM documento curado encontrado!")
            logger.info("💡 Verifique o arquivo curated_sources.json")
            logger.info("💡 Execute: python scripts/auto_curate.py")
        
        return documents
    
    def process_documents(self, documents: List[Document]) -> List[Document]:
        """
        Processa documentos em chunks com metadata científica preservada
        
        Args:
            documents: Lista de documentos para processar
        
        Returns:
            Lista de documentos processados (chunks) com metadata enriquecida
        """
        if not documents:
            logger.warning("⚠️ Nenhum documento para processar")
            return []
        
        logger.info(f"⚙️ Processando {len(documents)} documentos curados...")
        
        # 🆕 Text splitter otimizado para grounding
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=config.CHUNK_SIZE,
            chunk_overlap=config.CHUNK_OVERLAP,
            length_function=len,
            separators=["\n\n", "\n", ". ", " ", ""],  # Prioriza quebras semânticas
            is_separator_regex=False
        )
        
        try:
            # Split em chunks
            processed_docs = text_splitter.split_documents(documents)
            
            # 🆕 Enriquecer cada chunk com metadata adicional
            for i, doc in enumerate(processed_docs):
                # Metadata básico do chunk
                doc.metadata['chunk_id'] = i
                doc.metadata['chunk_size'] = len(doc.page_content)
                
                # 🆕 Calcular score de evidência baseado no tipo de fonte
                evidence_level = doc.metadata.get('evidence_level', 'D')
                evidence_info = config.EVIDENCE_LEVELS.get(
                    evidence_level, 
                    {'score': 0.4, 'name': 'Desconhecido'}
                )
                
                doc.metadata['evidence_score'] = evidence_info['score']
                doc.metadata['evidence_name'] = evidence_info['name']
            
            logger.info(f"✓ {len(processed_docs)} chunks criados")
            
            # Estatísticas
            avg_chunk_size = sum(len(d.page_content) for d in processed_docs) / len(processed_docs)
            logger.info(f"📊 Tamanho médio dos chunks: {avg_chunk_size:.0f} caracteres")
            
            # 🆕 Relatório de distribuição por nível de evidência
            evidence_dist = {}
            for doc in processed_docs:
                level = doc.metadata.get('evidence_level', 'Unknown')
                evidence_dist[level] = evidence_dist.get(level, 0) + 1
            
            logger.info("📊 Distribuição por nível de evidência:")
            for level in sorted(evidence_dist.keys()):
                count = evidence_dist[level]
                percentage = (count / len(processed_docs)) * 100
                level_name = config.EVIDENCE_LEVELS.get(level, {}).get('name', 'Desconhecido')
                logger.info(f"   Nível {level} ({level_name}): {count} chunks ({percentage:.1f}%)")
            
            return processed_docs
        
        except Exception as e:
            logger.error(f"❌ Erro ao processar documentos: {e}")
            import traceback
            traceback.print_exc()
            raise
    
    def _sanitize_metadata(self, documents: List[Document]) -> List[Document]:
        """
        🆕 Sanitiza metadados para compatibilidade com Chroma
        
        Chroma aceita apenas: str, int, float, bool ou None
        Remove/converte: listas, dicts, objetos complexos
        
        Args:
            documents: Lista de documentos com metadados
        
        Returns:
            Lista de documentos com metadados sanitizados
        """
        sanitized_docs = []
        complex_fields_found = set()
        
        for doc in documents:
            # Criar cópia dos metadados
            sanitized_metadata = {}
            
            for key, value in doc.metadata.items():
                # 🔥 REGRA 1: Converter listas em strings separadas por vírgula
                if isinstance(value, list):
                    sanitized_metadata[key] = ', '.join(str(v) for v in value)
                    complex_fields_found.add(f"{key} (list)")
                
                # 🔥 REGRA 2: Converter dicts em JSON string
                elif isinstance(value, dict):
                    sanitized_metadata[key] = json.dumps(value, ensure_ascii=False)
                    complex_fields_found.add(f"{key} (dict)")
                
                # 🔥 REGRA 3: Manter tipos aceitos (str, int, float, bool, None)
                elif isinstance(value, (str, int, float, bool, type(None))):
                    sanitized_metadata[key] = value
                
                # 🔥 REGRA 4: Converter outros tipos para string
                else:
                    try:
                        sanitized_metadata[key] = str(value)
                        complex_fields_found.add(f"{key} ({type(value).__name__})")
                    except:
                        logger.warning(f"⚠️ Ignorando metadata '{key}' (tipo não suportado: {type(value)})")
            
            # Criar novo documento com metadata sanitizada
            sanitized_doc = Document(
                page_content=doc.page_content,
                metadata=sanitized_metadata
            )
            
            sanitized_docs.append(sanitized_doc)
        
        # Log de campos convertidos
        if complex_fields_found:
            logger.info(f"🧹 Campos complexos convertidos para strings:")
            for field in sorted(complex_fields_found):
                logger.info(f"   • {field}")
        
        logger.info(f"✓ {len(sanitized_docs)} documentos sanitizados para Chroma")
        
        return sanitized_docs
    
    def create_vectorstore(self, documents: List[Document]) -> Chroma:
        """
        Cria vector store com documentos curados
        
        Args:
            documents: Lista de documentos (chunks) para indexar
        
        Returns:
            Vector store criado
        """
        if not documents:
            logger.error("❌ Nenhum documento para criar vector store")
            raise ValueError("Lista de documentos vazia")
        
        logger.info(f"🔨 Criando vector store com {len(documents)} chunks curados...")
        
        try:
            # 🆕 SANITIZAR METADADOS ANTES DE INSERIR NO CHROMA
            sanitized_documents = self._sanitize_metadata(documents)
            
            # Criar vector store com documentos sanitizados
            vectorstore = Chroma.from_documents(
                documents=sanitized_documents,  # 🔥 Usar documentos sanitizados
                embedding=self.embeddings,
                persist_directory=self.vectorstore_path,
                collection_name="nutrition_docs_curated"
            )
            
            self.vectorstore = vectorstore
            
            logger.info("✓ Vector store curado criado com sucesso")
            logger.info(f"💾 Salvo em: {self.vectorstore_path}")
            
            # Verificar estatísticas
            stats = self.get_document_stats()
            logger.info(f"📊 {stats['total_chunks']} chunks indexados no vector store")
            
            return vectorstore
        
        except Exception as e:
            logger.error(f"❌ Erro ao criar vector store: {e}")
            import traceback
            traceback.print_exc()
            raise
    
    def load_vectorstore(self) -> Optional[Chroma]:
        """
        Carrega vector store existente
        
        Returns:
            Vector store carregado ou None se não existir
        """
        vectorstore_path = Path(self.vectorstore_path)
        
        if not vectorstore_path.exists():
            logger.warning(f"⚠️ Vector store não encontrado em: {self.vectorstore_path}")
            return None
        
        try:
            logger.info(f"📂 Carregando vector store de: {self.vectorstore_path}")
            
            vectorstore = Chroma(
                persist_directory=self.vectorstore_path,
                embedding_function=self.embeddings,
                collection_name="nutrition_docs_curated"
            )
            
            self.vectorstore = vectorstore
            
            # Verificar estatísticas
            stats = self.get_document_stats()
            logger.info(f"✓ Vector store carregado com sucesso")
            logger.info(f"📊 {stats['total_chunks']} chunks disponíveis")
            
            return vectorstore
        
        except Exception as e:
            logger.warning(f"⚠️ Não foi possível carregar vector store: {e}")
            return None
    
    def add_documents(self, documents: List[Document]) -> None:
        """
        Adiciona novos documentos ao vector store existente
        
        Args:
            documents: Lista de documentos para adicionar
        """
        if self.vectorstore is None:
            logger.error("❌ Vector store não inicializado")
            raise ValueError("Vector store não inicializado. Use create_vectorstore() primeiro.")
        
        if not documents:
            logger.warning("⚠️ Nenhum documento para adicionar")
            return
        
        logger.info(f"➕ Adicionando {len(documents)} novos documentos...")
        
        try:
            # Processar documentos
            processed_docs = self.process_documents(documents)
            
            # 🆕 SANITIZAR antes de adicionar
            sanitized_docs = self._sanitize_metadata(processed_docs)
            
            # Adicionar ao vector store
            self.vectorstore.add_documents(sanitized_docs)
            
            logger.info(f"✓ {len(sanitized_docs)} novos chunks adicionados ao vector store")
        
        except Exception as e:
            logger.error(f"❌ Erro ao adicionar documentos: {e}")
            raise
    
    def get_retriever(self, k: int = config.TOP_K_RESULTS):
        """
        Retorna retriever configurado para busca
        
        Args:
            k: Número de documentos a recuperar
        
        Returns:
            Retriever configurado
        """
        if self.vectorstore is None:
            logger.error("❌ Vector store não inicializado")
            return None
        
        return self.vectorstore.as_retriever(
            search_type="similarity",
            search_kwargs={"k": k}
        )
    
    def search_documents(self, query: str, k: int = 5) -> List[tuple]:
        """
        Busca documentos similares à query
        
        Args:
            query: Texto de busca
            k: Número de resultados
        
        Returns:
            Lista de tuplas (documento, score)
        """
        if self.vectorstore is None:
            logger.error("❌ Vector store não inicializado")
            return []
        
        try:
            results = self.vectorstore.similarity_search_with_score(query, k=k)
            logger.info(f"🔍 {len(results)} resultados para: '{query[:50]}...'")
            return results
        
        except Exception as e:
            logger.error(f"❌ Erro ao buscar documentos: {e}")
            return []
    
    def get_document_stats(self) -> dict:
        """
        Retorna estatísticas sobre os documentos indexados
        
        Returns:
            Dicionário com estatísticas
        """
        if self.vectorstore is None:
            return {
                "total_chunks": 0,
                "collections": 0,
                "status": "Nenhum documento indexado",
                "vectorstore_path": self.vectorstore_path
            }
        
        try:
            collection = self.vectorstore._collection
            total_docs = collection.count()
            
            return {
                "total_chunks": total_docs,
                "collections": 1,
                "status": f"{total_docs} chunks curados indexados",
                "vectorstore_path": self.vectorstore_path,
                "collection_name": "nutrition_docs_curated"
            }
        
        except Exception as e:
            logger.error(f"❌ Erro ao obter estatísticas: {e}")
            return {
                "status": "Erro ao contar documentos", 
                "error": str(e)
            }
    
    def delete_vectorstore(self) -> bool:
        """
        Deleta o vector store (útil para reindexação)
        
        🆕 CORREÇÃO: Fecha conexão antes de deletar para evitar WinError 32
        
        Returns:
            True se deletado com sucesso
        """
        try:
            import shutil
            
            # 🆕 PASSO 1: Fechar conexão com vector store
            if self.vectorstore is not None:
                try:
                    logger.info("🔌 Fechando conexão com vector store...")
                    
                    # Limpar referência
                    self.vectorstore = None
                    
                    # Forçar garbage collection
                    gc.collect()
                    
                    # Aguardar release (Windows pode demorar)
                    time.sleep(1)
                    
                    logger.info("✓ Conexão fechada")
                
                except Exception as e:
                    logger.warning(f"⚠️ Erro ao fechar conexão: {e}")
            
            # 🆕 PASSO 2: Verificar se path existe
            if not os.path.exists(self.vectorstore_path):
                logger.warning(f"⚠️ Vector store não encontrado: {self.vectorstore_path}")
                return False
            
            # 🆕 PASSO 3: Tentar deletar com retry
            logger.info(f"🗑️ Deletando: {self.vectorstore_path}")
            
            max_attempts = 5
            for attempt in range(max_attempts):
                try:
                    shutil.rmtree(self.vectorstore_path)
                    logger.info(f"✓ Vector store deletado com sucesso")
                    return True
                
                except PermissionError as pe:
                    if attempt < max_attempts - 1:
                        wait_time = 2 * (attempt + 1)  # Backoff progressivo
                        logger.warning(
                            f"⏳ Arquivo em uso, aguardando {wait_time}s... "
                            f"(tentativa {attempt + 1}/{max_attempts})"
                        )
                        time.sleep(wait_time)
                        gc.collect()  # Tentar liberar memória novamente
                    else:
                        raise
                
                except Exception as e:
                    logger.error(f"❌ Erro inesperado: {e}")
                    raise
            
            return False
        
        except Exception as e:
            logger.error(f"❌ Erro ao deletar vector store: {e}")
            logger.info("💡 Soluções:")
            logger.info("   1. Feche todos os processos Python em execução")
            logger.info("   2. Feche o Streamlit se estiver rodando")
            logger.info("   3. Aguarde alguns segundos e tente novamente")
            logger.info("   4. Reinicie o terminal se necessário")
            return False
    
    def get_collection_info(self) -> dict:
        """
        Retorna informações detalhadas sobre a coleção
        
        Returns:
            Dicionário com informações da coleção
        """
        if self.vectorstore is None:
            return {"error": "Vector store não inicializado"}
        
        try:
            collection = self.vectorstore._collection
            
            return {
                "name": collection.name,
                "count": collection.count(),
                "metadata": collection.metadata if hasattr(collection, 'metadata') else None
            }
        
        except Exception as e:
            logger.error(f"❌ Erro ao obter informações da coleção: {e}")
            return {"error": str(e)}

# ============================================================================
# FUNÇÕES AUXILIARES
# ============================================================================

def initialize_document_manager() -> DocumentManager:
    """
    Inicializa gerenciador de documentos com configurações padrão
    
    Returns:
        DocumentManager inicializado
    """
    logger.info("🚀 Inicializando DocumentManager (modo curado)...")
    
    # Validar configuração
    if not config.GEMINI_API_KEY:
        logger.error("❌ GEMINI_API_KEY não configurada")
        raise ValueError("GEMINI_API_KEY não encontrada no arquivo .env")
    
    # Criar gerenciador
    manager = DocumentManager(
        api_key=config.GEMINI_API_KEY,
        vectorstore_path=config.VECTORSTORE_PATH
    )
    
    # Tentar carregar vector store existente
    vectorstore_path = Path(config.VECTORSTORE_PATH)
    if vectorstore_path.exists():
        logger.info("📂 Vector store existente encontrado")
        manager.load_vectorstore()
    else:
        logger.info("📁 Nenhum vector store encontrado (primeira execução)")
    
    return manager

def reindex_documents(force: bool = False) -> bool:
    """
    Reindexar documentos curados
    
    Args:
        force: Se True, deleta vector store existente antes de reindexar
    
    Returns:
        True se reindexação bem-sucedida
    """
    try:
        logger.info("🔄 Iniciando reindexação de documentos curados...")
        
        # Inicializar gerenciador
        manager = initialize_document_manager()
        
        # Deletar vector store se force=True
        if force and manager.vectorstore is not None:
            logger.info("🗑️ Deletando vector store existente...")
            
            if not manager.delete_vectorstore():
                logger.error("❌ Falha ao deletar vector store")
                logger.info("💡 Tente fechar todos os processos Python e execute novamente")
                return False
            
            # Aguardar para garantir que arquivo foi liberado
            logger.info("⏳ Aguardando 2 segundos...")
            time.sleep(2)
        
        # Carregar documentos curados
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
            logger.error("❌ Nenhum documento curado encontrado!")
            logger.info("💡 Adicione documentos à lista de curadoria primeiro:")
            logger.info("   python scripts/auto_curate.py --mode ASSISTED")
            return False
        
        logger.info(f"✓ {len(documents)} documentos carregados")
        
        # Processar documentos
        logger.info("⚙️ Processando documentos em chunks...")
        processed_docs = manager.process_documents(documents)
        
        if not processed_docs:
            logger.error("❌ Nenhum chunk criado!")
            return False
        
        logger.info(f"✓ {len(processed_docs)} chunks criados")
        
        # Criar vector store
        logger.info("💾 Criando vector store...")
        manager.create_vectorstore(processed_docs)
        
        # Verificar resultado
        stats = manager.get_document_stats()
        
        logger.info("=" * 80)
        logger.info("✅ REINDEXAÇÃO CONCLUÍDA COM SUCESSO!")
        logger.info("=" * 80)
        logger.info(f"📊 Estatísticas:")
        logger.info(f"   • Documentos processados: {len(documents)}")
        logger.info(f"   • Chunks indexados: {stats['total_chunks']}")
        logger.info(f"   • Vector store: {stats['vectorstore_path']}")
        logger.info("=" * 80)
        
        return True
    
    except Exception as e:
        logger.error(f"❌ Erro durante reindexação: {e}")
        import traceback
        traceback.print_exc()
        return False

# ============================================================================
# TESTE STANDALONE
# ============================================================================

if __name__ == "__main__":
    """
    Teste standalone do DocumentManager
    """
    print("=" * 80)
    print("🧪 TESTE DO DOCUMENT MANAGER (MODO CURADO)")
    print("=" * 80)
    
    try:
        # Inicializar
        manager = initialize_document_manager()
        
        # Verificar estatísticas
        stats = manager.get_document_stats()
        print(f"\n📊 Estatísticas: {stats}")
        
        # Testar busca (se houver documentos)
        if stats['total_chunks'] > 0:
            print("\n🔍 Testando busca...")
            results = manager.search_documents("alimentação saudável", k=3)
            print(f"  Encontrados {len(results)} resultados")
            
            if results:
                print("\n📄 Primeiro resultado:")
                doc, score = results[0]
                print(f"  Score: {score:.4f}")
                print(f"  Evidência: {doc.metadata.get('evidence_level', 'N/A')}")
                print(f"  Fonte: {doc.metadata.get('title', 'N/A')}")
                print(f"  Autoridade: {doc.metadata.get('authority', 'N/A')}")
                print(f"  Conteúdo: {doc.page_content[:200]}...")
        
        print("\n✅ Teste concluído com sucesso!")
    
    except Exception as e:
        print(f"\n❌ Erro no teste: {e}")
        import traceback
        traceback.print_exc()
