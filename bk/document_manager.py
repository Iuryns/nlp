# document_manager.py
"""
Módulo de Gerenciamento de Documentos para o Chatbot RAG de Nutrição
Responsável por carregar, processar e indexar documentos
Versão atualizada com singleton de embeddings
"""
import os
import logging
from pathlib import Path
from typing import List, Optional
from datetime import datetime

from langchain_community.document_loaders import (
    PyPDFLoader,
    TextLoader,
    DirectoryLoader
)
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import Chroma
from langchain_core.documents import Document

import config
from embeddings_manager import get_embeddings

# Configurar logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DocumentManager:
    """
    Gerenciador de documentos nutricional
    Carrega, processa e indexa documentos para o sistema RAG
    """
    
    def __init__(self, api_key: str, vectorstore_path: str = "./vectorstore"):
        """
        Inicializa o gerenciador de documentos
        
        Args:
            api_key: Chave da API Gemini
            vectorstore_path: Caminho para salvar o vector store
        """
        self.api_key = api_key
        self.vectorstore_path = vectorstore_path
        self.vectorstore = None
        self.documents_metadata = []
        
        # Criar diretório se não existir
        Path(self.vectorstore_path).mkdir(parents=True, exist_ok=True)
        
        # Usar singleton de embeddings para evitar múltiplas inicializações
        try:
            self.embeddings = get_embeddings()
            logger.info("✓ Embeddings obtidos do manager singleton")
        except Exception as e:
            logger.error(f"❌ Erro ao obter embeddings: {e}")
            raise
        
        logger.info("✓ DocumentManager inicializado com sucesso")
    
    def load_documents_from_directory(self, directory: str) -> List[Document]:
        """
        Carrega documentos de um diretório
        Suporta: PDF, TXT
        
        Args:
            directory: Caminho do diretório com documentos
            
        Returns:
            Lista de documentos carregados
        """
        logger.info(f"📂 Carregando documentos do diretório: {directory}")
        documents = []
        
        # Verificar se diretório existe
        if not os.path.exists(directory):
            logger.error(f"❌ Diretório não encontrado: {directory}")
            return documents
        
        # Configurar loader para PDFs
        try:
            pdf_loader = DirectoryLoader(
                directory,
                glob="**/*.pdf",
                loader_cls=PyPDFLoader,
                show_progress=True,
                use_multithreading=True
            )
            pdf_docs = pdf_loader.load()
            documents.extend(pdf_docs)
            logger.info(f"✓ {len(pdf_docs)} documentos PDF carregados")
        except Exception as e:
            logger.warning(f"⚠️ Erro ao carregar PDFs: {e}")
        
        # Configurar loader para TXTs
        try:
            txt_loader = DirectoryLoader(
                directory,
                glob="**/*.txt",
                loader_cls=TextLoader,
                loader_kwargs={'encoding': 'utf-8'},
                show_progress=True
            )
            txt_docs = txt_loader.load()
            documents.extend(txt_docs)
            logger.info(f"✓ {len(txt_docs)} documentos TXT carregados")
        except Exception as e:
            logger.warning(f"⚠️ Erro ao carregar TXTs: {e}")
        
        # Adicionar metadata de carregamento
        for doc in documents:
            if 'load_timestamp' not in doc.metadata:
                doc.metadata['load_timestamp'] = datetime.now().isoformat()
        
        logger.info(f"📊 Total de documentos carregados: {len(documents)}")
        
        if len(documents) == 0:
            logger.warning(f"⚠️ Nenhum documento encontrado em {directory}")
            logger.warning("   Adicione arquivos PDF ou TXT nesta pasta")
        
        return documents
    
    def process_documents(self, documents: List[Document]) -> List[Document]:
        """
        Processa documentos usando RecursiveCharacterTextSplitter
        Divide em chunks menores para melhor processamento RAG
        
        Args:
            documents: Lista de documentos para processar
            
        Returns:
            Lista de documentos processados (chunks)
        """
        if not documents:
            logger.warning("⚠️ Nenhum documento para processar")
            return []
        
        logger.info(f"⚙️ Processando {len(documents)} documentos...")
        
        # Configurar text splitter
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=config.CHUNK_SIZE,
            chunk_overlap=config.CHUNK_OVERLAP,
            length_function=len,
            separators=["\n\n", "\n", " ", ""],
            is_separator_regex=False
        )
        
        try:
            processed_docs = text_splitter.split_documents(documents)
            
            # Adicionar metadata adicional aos chunks
            for i, doc in enumerate(processed_docs):
                doc.metadata['chunk_id'] = i
                doc.metadata['chunk_size'] = len(doc.page_content)
            
            logger.info(f"✓ Documentos processados em {len(processed_docs)} chunks")
            logger.info(f"📊 Tamanho médio dos chunks: {sum(len(d.page_content) for d in processed_docs) / len(processed_docs):.0f} caracteres")
            
            return processed_docs
            
        except Exception as e:
            logger.error(f"❌ Erro ao processar documentos: {e}")
            raise
    
    def create_vectorstore(self, documents: List[Document]) -> Chroma:
        """
        Cria um vector store usando Chroma com os documentos processados
        
        Args:
            documents: Lista de documentos (chunks) para indexar
            
        Returns:
            Vector store criado
        """
        if not documents:
            logger.error("❌ Nenhum documento para criar vector store")
            raise ValueError("Lista de documentos vazia")
        
        logger.info(f"🔨 Criando vector store com {len(documents)} chunks...")
        
        try:
            vectorstore = Chroma.from_documents(
                documents=documents,
                embedding=self.embeddings,
                persist_directory=self.vectorstore_path,
                collection_name="nutrition_docs"
            )
            
            self.vectorstore = vectorstore
            logger.info("✓ Vector store criado com sucesso")
            logger.info(f"💾 Salvo em: {self.vectorstore_path}")
            
            # Verificar se foi persistido
            stats = self.get_document_stats()
            logger.info(f"📊 {stats['total_chunks']} chunks indexados no vector store")
            
            return vectorstore
            
        except Exception as e:
            logger.error(f"❌ Erro ao criar vector store: {e}")
            raise
    
    def load_vectorstore(self) -> Optional[Chroma]:
        """
        Carrega um vector store existente
        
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
                collection_name="nutrition_docs"
            )
            
            self.vectorstore = vectorstore
            
            # Verificar quantos documentos foram carregados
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
            processed_docs = self.process_documents(documents)
            self.vectorstore.add_documents(processed_docs)
            logger.info(f"✓ {len(processed_docs)} novos chunks adicionados ao vector store")
            
        except Exception as e:
            logger.error(f"❌ Erro ao adicionar documentos: {e}")
            raise
    
    def get_retriever(self, k: int = config.TOP_K_RESULTS):
        """
        Retorna um retriever configurado para busca de documentos
        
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
            results = self.vectorstore.similarity_search_with_scores(query, k=k)
            logger.info(f"🔍 Encontrados {len(results)} resultados para: '{query[:50]}...'")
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
                "status": f"{total_docs} chunks indexados",
                "vectorstore_path": self.vectorstore_path,
                "collection_name": "nutrition_docs"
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
        
        Returns:
            True se deletado com sucesso
        """
        try:
            import shutil
            
            if os.path.exists(self.vectorstore_path):
                shutil.rmtree(self.vectorstore_path)
                self.vectorstore = None
                logger.info(f"✓ Vector store deletado: {self.vectorstore_path}")
                return True
            else:
                logger.warning(f"⚠️ Vector store não encontrado: {self.vectorstore_path}")
                return False
                
        except Exception as e:
            logger.error(f"❌ Erro ao deletar vector store: {e}")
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


def initialize_document_manager() -> DocumentManager:
    """
    Função auxiliar para inicializar o gerenciador de documentos
    com configurações padrão
    
    Returns:
        DocumentManager inicializado
    """
    logger.info("🚀 Inicializando DocumentManager...")
    
    # Validar configuração
    if not config.GEMINI_API_KEY:
        logger.error("❌ GEMINI_API_KEY não configurada")
        raise ValueError("GEMINI_API_KEY não encontrada no .env")
    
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


# Função para reindexar documentos (útil para manutenção)
def reindex_documents(force: bool = False) -> bool:
    """
    Reindexar todos os documentos do diretório
    
    Args:
        force: Se True, deleta vector store existente antes
        
    Returns:
        True se reindexação bem-sucedida
    """
    try:
        logger.info("🔄 Iniciando reindexação de documentos...")
        
        manager = initialize_document_manager()
        
        # Deletar vector store existente se force=True
        if force and manager.vectorstore is not None:
            logger.info("🗑️ Deletando vector store existente...")
            manager.delete_vectorstore()
        
        # Carregar documentos
        doc_path = Path(config.DOCUMENTS_PATH)
        if not doc_path.exists():
            logger.error(f"❌ Diretório de documentos não encontrado: {doc_path}")
            return False
        
        documents = manager.load_documents_from_directory(str(doc_path))
        
        if not documents:
            logger.error("❌ Nenhum documento encontrado para indexar")
            return False
        
        # Processar e indexar
        processed_docs = manager.process_documents(documents)
        manager.create_vectorstore(processed_docs)
        
        logger.info("✅ Reindexação concluída com sucesso!")
        return True
        
    except Exception as e:
        logger.error(f"❌ Erro durante reindexação: {e}")
        return False


if __name__ == "__main__":
    """
    Teste standalone do DocumentManager
    """
    print("=" * 80)
    print("🧪 TESTE DO DOCUMENT MANAGER")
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
            print(f"   Encontrados {len(results)} resultados")
            
            if results:
                print("\n📄 Primeiro resultado:")
                doc, score = results[0]
                print(f"   Score: {score:.4f}")
                print(f"   Conteúdo: {doc.page_content[:200]}...")
        
        print("\n✅ Teste concluído com sucesso!")
        
    except Exception as e:
        print(f"\n❌ Erro no teste: {e}")
        import traceback
        traceback.print_exc()
