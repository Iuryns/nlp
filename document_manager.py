# document_manager.py
"""
Gerenciador de Documentos com Curadoria Integrada
Versão TCC: 3.0 - Otimizado e Com Validação Robusta
"""

import logging
from pathlib import Path
from typing import List, Dict, Optional
from datetime import datetime
import gc

from langchain_community.document_loaders import PyPDFDirectoryLoader, PyPDFLoader
try:
    from langchain_text_splitters import RecursiveCharacterTextSplitter
except ImportError:
    from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import Chroma
try:
    from langchain_core.documents import Document
except ImportError:
    from langchain.schema import Document

import config
from embeddings_manager import get_embeddings_manager
from document_curator import get_document_curator

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DocumentManager:
    """
    Gerenciador de documentos com curadoria e vector store
    
    Funcionalidades:
    - Carregamento apenas de documentos curados
    - Chunking inteligente
    - Metadados enriquecidos
    - Vector store persistente
    - Validação de qualidade
    """
    
    def __init__(self):
        """Inicializa gerenciador de documentos"""
        logger.info("🚀 Inicializando DocumentManager (modo curado)...")
        
        # Obter embeddings do singleton
        embeddings_manager = get_embeddings_manager()
        self.embeddings = embeddings_manager.get_langchain_embeddings()
        logger.info("✓ Embeddings obtidos do manager singleton")
        
        self.vectorstore = None
        self.curator = get_document_curator()
        
        logger.info("✓ DocumentManager inicializado (modo curado)")
    
    def _get_evidence_info(self, evidence_level: str) -> Dict[str, any]:
        """
        Retorna informações sobre o nível de evidência
        
        Args:
            evidence_level: Nível (A, B, C, D)
        
        Returns:
            Dict com score e nome
        """
        evidence_map = {
            'A': {'score': 1.0, 'name': 'Diretriz Oficial'},
            'B': {'score': 0.8, 'name': 'Literatura Acadêmica'},
            'C': {'score': 0.6, 'name': 'Trabalho Científico'},
            'D': {'score': 0.4, 'name': 'Material Educativo'}
        }
        
        return evidence_map.get(evidence_level, {'score': 0.4, 'name': 'Desconhecido'})
    
    def load_documents_from_directory(
        self,
        directory: str,
        validate_curation: bool = True
    ) -> List[Document]:
        """
        Carrega apenas documentos aprovados na curadoria
        
        Args:
            directory: Diretório contendo os PDFs
            validate_curation: Se True, valida curadoria
        
        Returns:
            Lista de documentos carregados
        """
        logger.info(f"📂 Carregando documentos curados de: {directory}")
        
        # Obter lista de documentos aprovados
        approved_files = self.curator.get_approved_files()
        
        if not approved_files:
            logger.error("❌ NENHUM documento curado encontrado!")
            logger.info("💡 Verifique o arquivo curated_sources.json")
            logger.info("💡 Execute: python scripts/auto_curate.py")
            return []
        
        logger.info(f"📋 {len(approved_files)} documentos aprovados na lista de curadoria")
        
        documents = []
        doc_path = Path(directory)
        
        # Carregar cada PDF aprovado
        for i, filename in enumerate(approved_files, 1):
            pdf_path = doc_path / filename
            
            if not pdf_path.exists():
                logger.warning(f"⚠️ Arquivo não encontrado: {filename}")
                continue
            
            try:
                # Carregar PDF
                loader = PyPDFLoader(str(pdf_path))
                pdf_docs = loader.load()
                
                # Obter metadados da curadoria
                metadata = self.curator.get_metadata(filename)
                
                # Enriquecer metadados de cada página
                for doc in pdf_docs:
                    # Mesclar metadados da curadoria com metadados do PDF
                    doc.metadata.update({
                        'filename': filename,
                        'title': metadata.get('title', filename),
                        'author': metadata.get('author', 'Desconhecido'),
                        'year': metadata.get('year', 'N/A'),
                        'evidence_level': metadata.get('evidence_level', 'D'),
                        'area': metadata.get('area', 'nutrição_geral'),
                        'source_type': metadata.get('source_type', 'book'),
                        'language': metadata.get('language', 'pt'),
                        'authority': metadata.get('authority', 'N/A'),
                        'load_timestamp': datetime.now().isoformat()
                    })
                    
                    # Adicionar metadados opcionais se existirem
                    for optional_key in ['isbn', 'doi', 'publisher', 'edition', 'keywords']:
                        if optional_key in metadata:
                            doc.metadata[optional_key] = metadata[optional_key]
                
                documents.extend(pdf_docs)
                
                # Log de progresso
                evidence = metadata.get('evidence_level', 'D')
                score = metadata.get('evidence_score', 0.4)
                logger.info(f"  ✓ {filename} (Evidência: {evidence}, Score: {score})")
            
            except Exception as e:
                logger.error(f"❌ Erro ao carregar {filename}: {e}")
                continue
        
        if validate_curation:
            logger.info(f"✓ {len(documents)}/{len(approved_files)} PDFs aprovados carregados")
        
        logger.info(f"📊 Total de documentos curados carregados: {len(documents)}")
        
        return documents
    
    def process_documents(self, documents: List[Document]) -> List[Document]:
        """
        Processa documentos: chunking e enriquecimento de metadados
        
        Args:
            documents: Lista de documentos
        
        Returns:
            Lista de chunks processados
        """
        logger.info(f"⚙️ Processando {len(documents)} documentos curados...")
        
        # Text splitter
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=config.CHUNK_SIZE,
            chunk_overlap=config.CHUNK_OVERLAP,
            length_function=len,
            separators=["\n\n", "\n", ". ", " ", ""]
        )
        
        # Split documents
        chunks = text_splitter.split_documents(documents)
        
        # Enriquecer metadados de cada chunk
        for i, doc in enumerate(chunks):
            # Adicionar informações de evidência
            evidence_level = doc.metadata.get('evidence_level', 'D')
            evidence_info = self._get_evidence_info(evidence_level)
            
            # Verificar tipo de evidence_info (correção do bug)
            if isinstance(evidence_info, dict):
                doc.metadata['evidence_score'] = evidence_info.get('score', 0.4)
                doc.metadata['evidence_name'] = evidence_info.get('name', 'Desconhecido')
            elif isinstance(evidence_info, (int, float)):
                # Compatibilidade com versões antigas
                doc.metadata['evidence_score'] = float(evidence_info)
                doc.metadata['evidence_name'] = f'Nível {evidence_level}'
            else:
                # Fallback
                doc.metadata['evidence_score'] = 0.4
                doc.metadata['evidence_name'] = 'Desconhecido'
            
            # Adicionar ID do chunk
            doc.metadata['chunk_id'] = i
            doc.metadata['chunk_size'] = len(doc.page_content)
        
        logger.info(f"✓ {len(chunks)} chunks processados")
        
        return chunks
    
    def create_vectorstore(
        self,
        documents: List[Document],
        persist_directory: str = None
    ) -> Chroma:
        """
        Cria vector store a partir dos documentos
        
        Args:
            documents: Lista de documentos processados
            persist_directory: Diretório para persistência
        
        Returns:
            Vector store criado
        """
        if not documents:
            logger.error("❌ Nenhum documento para indexar")
            return None
        
        persist_dir = persist_directory or config.VECTORSTORE_PATH
        
        logger.info(f"💾 Criando vector store com {len(documents)} chunks...")
        logger.info(f"   Diretório: {persist_dir}")
        
        try:
            # Criar vector store
            vectorstore = Chroma.from_documents(
                documents=documents,
                embedding=self.embeddings,
                persist_directory=persist_dir
            )
            
            self.vectorstore = vectorstore
            
            logger.info("✓ Vector store criado com sucesso!")
            
            # Verificar contagem
            collection = vectorstore._collection
            count = collection.count()
            logger.info(f"✓ {count} chunks indexados")
            
            return vectorstore
        
        except Exception as e:
            logger.error(f"❌ Erro ao criar vector store: {e}")
            raise
    
    def load_vectorstore(
        self,
        persist_directory: str = None
    ) -> Optional[Chroma]:
        """
        Carrega vector store existente
        
        Args:
            persist_directory: Diretório do vector store
        
        Returns:
            Vector store carregado ou None
        """
        persist_dir = persist_directory or config.VECTORSTORE_PATH
        
        # Verificar se existe
        if not Path(persist_dir).exists():
            logger.warning(f"⚠️ Vector store não encontrado em: {persist_dir}")
            return None
        
        logger.info(f"📂 Carregando vector store de: {persist_dir}")
        
        try:
            vectorstore = Chroma(
                persist_directory=persist_dir,
                embedding_function=self.embeddings
            )
            
            self.vectorstore = vectorstore
            
            logger.info("✓ Vector store carregado com sucesso")
            
            # Contar chunks
            try:
                collection = vectorstore._collection
                count = collection.count()
                logger.info(f"📊 {count} chunks disponíveis")
            except:
                logger.warning("⚠️ Não foi possível contar chunks")
            
            return vectorstore
        
        except Exception as e:
            logger.error(f"❌ Erro ao carregar vector store: {e}")
            return None
    
    def search_similar_documents(
        self,
        query: str,
        k: int = 5,
        filter_dict: Dict = None
    ) -> List[Document]:
        """
        Busca documentos similares
        
        Args:
            query: Query de busca
            k: Número de resultados
            filter_dict: Filtros de metadados
        
        Returns:
            Lista de documentos similares
        """
        if not self.vectorstore:
            self.vectorstore = self.load_vectorstore()
        
        if not self.vectorstore:
            logger.error("❌ Vector store não disponível")
            return []
        
        try:
            if filter_dict:
                results = self.vectorstore.similarity_search(
                    query,
                    k=k,
                    filter=filter_dict
                )
            else:
                results = self.vectorstore.similarity_search(query, k=k)
            
            return results
        
        except Exception as e:
            logger.error(f"❌ Erro na busca: {e}")
            return []
    
    def get_retriever(self, k: int = config.TOP_K_DOCUMENTS):
        """
        Retorna retriever do vector store
        
        Args:
            k: Número de documentos a recuperar
        
        Returns:
            Retriever configurado
        """
        if not self.vectorstore:
            self.vectorstore = self.load_vectorstore()
        
        if not self.vectorstore:
            logger.error("❌ Vector store não disponível")
            return None
        
        return self.vectorstore.as_retriever(
            search_kwargs={"k": k}
        )
    
    def get_stats(self) -> Dict:
        """
        Retorna estatísticas do vector store
        
        Returns:
            Dict com estatísticas
        """
        if not self.vectorstore:
            self.vectorstore = self.load_vectorstore()
        
        if not self.vectorstore:
            return {"error": "Vector store não disponível"}
        
        try:
            collection = self.vectorstore._collection
            count = collection.count()
            
            # Estatísticas por nível de evidência
            evidence_stats = {}
            for level in ['A', 'B', 'C', 'D']:
                results = self.vectorstore.get(
                    where={"evidence_level": level},
                    limit=10000
                )
                evidence_stats[level] = len(results['ids']) if results else 0
            
            return {
                'total_chunks': count,
                'by_evidence_level': evidence_stats,
                'vectorstore_path': config.VECTORSTORE_PATH
            }
        
        except Exception as e:
            logger.error(f"❌ Erro ao obter estatísticas: {e}")
            return {"error": str(e)}
    
    def delete_vectorstore(self, persist_directory: str = None):
        """
        Deleta vector store
        
        Args:
            persist_directory: Diretório do vector store
        """
        persist_dir = persist_directory or config.VECTORSTORE_PATH
        
        import shutil
        
        try:
            if Path(persist_dir).exists():
                shutil.rmtree(persist_dir)
                logger.info(f"✓ Vector store deletado: {persist_dir}")
            else:
                logger.info(f"ℹ️ Vector store não existe: {persist_dir}")
            
            self.vectorstore = None
            gc.collect()
        
        except Exception as e:
            logger.error(f"❌ Erro ao deletar vector store: {e}")

# ============================================================================
# SINGLETON GLOBAL
# ============================================================================

_document_manager_instance = None

def initialize_document_manager() -> DocumentManager:
    """
    Inicializa e retorna instância singleton do DocumentManager
    
    Returns:
        Instância única do DocumentManager
    """
    global _document_manager_instance
    
    if _document_manager_instance is None:
        _document_manager_instance = DocumentManager()
    
    return _document_manager_instance

def get_document_manager() -> DocumentManager:
    """
    Retorna instância do DocumentManager
    
    Returns:
        DocumentManager
    """
    return initialize_document_manager()

# ============================================================================
# FUNÇÕES DE CONVENIÊNCIA
# ============================================================================

def load_curated_documents(directory: str = None) -> List[Document]:
    """
    Função de conveniência para carregar documentos curados
    
    Args:
        directory: Diretório dos PDFs
    
    Returns:
        Lista de documentos
    """
    doc_manager = get_document_manager()
    directory = directory or config.DOCUMENTS_PATH
    return doc_manager.load_documents_from_directory(directory)

def create_or_load_vectorstore() -> Optional[Chroma]:
    """
    Função de conveniência para criar ou carregar vectorstore
    
    Returns:
        Vectorstore
    """
    doc_manager = get_document_manager()
    
    # Tentar carregar existente
    vectorstore = doc_manager.load_vectorstore()
    
    if vectorstore:
        return vectorstore
    
    # Se não existir, criar novo
    logger.info("ℹ️ Vector store não encontrado. Criando novo...")
    documents = load_curated_documents()
    
    if not documents:
        logger.error("❌ Nenhum documento para indexar")
        return None
    
    processed_docs = doc_manager.process_documents(documents)
    vectorstore = doc_manager.create_vectorstore(processed_docs)
    
    return vectorstore

# ============================================================================
# TESTE
# ============================================================================

if __name__ == "__main__":
    print("=" * 80)
    print("🧪 TESTE DO DOCUMENT MANAGER")
    print("=" * 80)
    
    # Inicializar
    doc_manager = initialize_document_manager()
    
    # Carregar documentos curados
    print("\n1. Carregando documentos curados...")
    documents = doc_manager.load_documents_from_directory(config.DOCUMENTS_PATH)
    print(f"✓ {len(documents)} documentos carregados")
    
    if documents:
        # Processar
        print("\n2. Processando documentos...")
        processed = doc_manager.process_documents(documents)
        print(f"✓ {len(processed)} chunks processados")
        
        # Estatísticas
        print("\n3. Estatísticas:")
        stats = doc_manager.get_stats()
        for key, value in stats.items():
            print(f"   {key}: {value}")
    
    print("\n" + "=" * 80)
    print("✅ TESTE CONCLUÍDO")
    print("=" * 80)
