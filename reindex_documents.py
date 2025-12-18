# reindex_documents.py
"""
Script de Reindexação Forçada de Documentos Curados
Versão TCC: 3.0 - Com Tratamento de Erros Robusto e Fallback
"""

import os
import sys
import time
import logging
import shutil
from pathlib import Path
from typing import List
import gc
import psutil

import config
from document_manager import DocumentManager, initialize_document_manager
from document_curator import get_document_curator

logging.basicConfig(
    level=logging.INFO,
    format='%(levelname)s:%(name)s:%(message)s'
)
logger = logging.getLogger(__name__)

def kill_processes_using_vectorstore(vectorstore_path: Path):
    """
    Mata processos que estão usando o vector store
    
    Args:
        vectorstore_path: Caminho do vector store
    """
    if not vectorstore_path.exists():
        return
    
    db_file = vectorstore_path / "chroma.sqlite3"
    
    if not db_file.exists():
        return
    
    killed = []
    
    try:
        # Pegar PID atual
        current_pid = os.getpid()
        
        # Procurar processos usando o arquivo
        for proc in psutil.process_iter(['pid', 'name']):
            try:
                # Ignorar processo atual
                if proc.info['pid'] == current_pid:
                    continue
                
                # Verificar se é Python
                if 'python' in proc.info['name'].lower():
                    try:
                        # Verificar arquivos abertos
                        for file in proc.open_files():
                            if str(db_file) in file.path:
                                logger.warning(f"⚠️ Matando processo {proc.info['pid']} ({proc.info['name']})")
                                proc.kill()
                                killed.append(proc.info['pid'])
                                break
                    except (psutil.NoSuchProcess, psutil.AccessDenied):
                        pass
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
        
        if killed:
            logger.info(f"✓ {len(killed)} processo(s) finalizados")
            time.sleep(2)
    
    except Exception as e:
        logger.warning(f"⚠️ Erro ao verificar processos: {e}")

def force_delete_vectorstore(vectorstore_path: Path, max_retries: int = 5):
    """
    Força deleção do vector store (renomeia se não conseguir deletar)
    
    Args:
        vectorstore_path: Caminho do vector store
        max_retries: Número máximo de tentativas
    
    Returns:
        True se deletado com sucesso
        "renamed" se foi renomeado
        False se falhou completamente
    """
    if not vectorstore_path.exists():
        logger.info("ℹ️ Vector store não existe")
        return True
    
    logger.info(f"🗑️ Deletando vector store: {vectorstore_path}")
    
    # Tentar fechar conexões
    gc.collect()
    time.sleep(1)
    
    for attempt in range(max_retries):
        try:
            # Matar processos na primeira tentativa
            if attempt == 0:
                kill_processes_using_vectorstore(vectorstore_path)
            
            # Tentar deletar
            shutil.rmtree(vectorstore_path)
            logger.info("✓ Vector store deletado com sucesso")
            return True
        
        except PermissionError as e:
            wait_time = (attempt + 1) * 2
            logger.warning(f"⏳ Arquivo em uso, aguardando {wait_time}s... (tentativa {attempt + 1}/{max_retries})")
            
            if attempt < max_retries - 1:
                time.sleep(wait_time)
            else:
                # FALLBACK: Renomear ao invés de deletar
                logger.warning(f"⚠️ Não foi possível deletar. Tentando renomear...")
                
                try:
                    # Renomear para backup com timestamp
                    timestamp = time.strftime("%Y%m%d_%H%M%S")
                    backup_path = vectorstore_path.parent / f"vectorstore_old_{timestamp}"
                    
                    # Tentar renomear várias vezes
                    for i in range(3):
                        try:
                            vectorstore_path.rename(backup_path)
                            logger.info(f"✓ Vector store antigo renomeado para: {backup_path.name}")
                            logger.info(f"💡 Você pode deletá-lo manualmente depois")
                            return "renamed"
                        except Exception as rename_err:
                            if i < 2:
                                time.sleep(2)
                            else:
                                logger.error(f"❌ Erro ao renomear: {rename_err}")
                    
                    # Se tudo falhar
                    logger.error("❌ Não foi possível nem deletar nem renomear")
                    return False
                
                except Exception as rename_error:
                    logger.error(f"❌ Erro fatal ao renomear: {rename_error}")
                    return False
        
        except Exception as e:
            logger.error(f"❌ Erro ao deletar: {e}")
            return False
    
    return False

def validate_pdf(pdf_path: Path) -> bool:
    """
    Valida se um PDF pode ser processado
    
    Args:
        pdf_path: Caminho do PDF
    
    Returns:
        True se PDF é válido
    """
    try:
        import PyPDF2
        
        with open(pdf_path, 'rb') as f:
            reader = PyPDF2.PdfReader(f)
            
            # Verificar se tem páginas
            if len(reader.pages) == 0:
                logger.error(f"❌ PDF sem páginas: {pdf_path.name}")
                return False
            
            # Tentar ler primeira página
            try:
                text = reader.pages[0].extract_text()
                if not text or len(text.strip()) < 10:
                    logger.warning(f"⚠️ PDF com pouco texto extraível: {pdf_path.name}")
                    # Não falhar por isso, pode ser escaneado
            except:
                logger.warning(f"⚠️ Erro ao extrair texto de: {pdf_path.name}")
            
            return True
    
    except Exception as e:
        logger.error(f"❌ PDF inválido/corrompido: {pdf_path.name}")
        logger.error(f"   Erro: {str(e)[:100]}")
        return False

def remove_invalid_pdfs(documents_path: Path) -> List[str]:
    """
    Remove PDFs inválidos da curadoria
    
    Args:
        documents_path: Pasta de documentos
    
    Returns:
        Lista de PDFs inválidos
    """
    curator = get_document_curator()
    approved = curator.get_approved_files()
    
    invalid_pdfs = []
    
    logger.info("🔍 Validando PDFs curados...")
    
    for filename in approved:
        pdf_path = documents_path / filename
        
        if not pdf_path.exists():
            logger.warning(f"⚠️ Arquivo não encontrado: {filename}")
            invalid_pdfs.append(filename)
            continue
        
        if not validate_pdf(pdf_path):
            invalid_pdfs.append(filename)
    
    if invalid_pdfs:
        logger.warning(f"\n⚠️ {len(invalid_pdfs)} PDF(s) inválido(s) encontrado(s):")
        for filename in invalid_pdfs:
            logger.warning(f"   - {filename}")
        
        response = input("\n❓ Remover da curadoria? (s/N): ").strip().lower()
        
        if response == 's':
            for filename in invalid_pdfs:
                curator.remove_approval(filename)
            logger.info("✓ PDFs inválidos removidos da curadoria")
        else:
            logger.info("⏭️ Mantendo PDFs inválidos (eles serão ignorados)")
    else:
        logger.info("✓ Todos os PDFs estão válidos")
    
    return invalid_pdfs

def reindex_documents(force: bool = False, skip_validation: bool = False):
    """
    Reindexação forçada de documentos curados
    
    Args:
        force: Força deleção do vector store existente
        skip_validation: Pula validação de PDFs
    
    Returns:
        True se bem-sucedido
    """
    logger.info("=" * 80)
    logger.info("🔄 REINDEXAÇÃO DE DOCUMENTOS CURADOS")
    logger.info("=" * 80)
    
    # 1. Verificar documentos curados
    curator = get_document_curator()
    approved_docs = curator.get_approved_files()
    
    if not approved_docs:
        logger.error("❌ Nenhum documento curado encontrado!")
        logger.info("💡 Execute: python document_curator.py --batch")
        return False
    
    logger.info(f"📋 {len(approved_docs)} documentos aprovados para indexação")
    
    # 2. Validar PDFs (opcional)
    documents_path = Path(config.DOCUMENTS_PATH)
    invalid_pdfs = []
    
    if not skip_validation:
        invalid_pdfs = remove_invalid_pdfs(documents_path)
    
    # 3. Carregar DocumentManager
    try:
        doc_manager = initialize_document_manager()
    except Exception as e:
        logger.error(f"❌ Erro ao inicializar DocumentManager: {e}")
        return False
    
    # 4. Deletar vector store se necessário
    if force:
        vectorstore_path = Path(config.VECTORSTORE_PATH)
        
        if vectorstore_path.exists():
            # Fechar conexão primeiro
            if doc_manager.vectorstore is not None:
                logger.info("🔌 Fechando conexão com vector store...")
                try:
                    if hasattr(doc_manager.vectorstore, '_client'):
                        doc_manager.vectorstore._client.reset()
                except:
                    pass
                doc_manager.vectorstore = None
                time.sleep(1)
            
            # Forçar deleção/renomeação
            delete_result = force_delete_vectorstore(vectorstore_path)
            
            if delete_result == "renamed":
                logger.info("✓ Vector store antigo renomeado. Criando novo...")
            elif not delete_result:
                logger.error("❌ Não foi possível deletar o vector store")
                logger.info("\n💡 SOLUÇÕES:")
                logger.info("   1. Feche TODOS os processos Python:")
                logger.info("      taskkill /F /IM python.exe /T")
                logger.info("   2. Delete manualmente:")
                logger.info(f"      Remove-Item -Recurse -Force '{vectorstore_path}'")
                logger.info("   3. Execute novamente sem --force:")
                logger.info("      python reindex_documents.py")
                return False
            
            # Limpar referência
            doc_manager.vectorstore = None
            gc.collect()
            time.sleep(1)
    
    # 5. Carregar documentos
    logger.info(f"📂 Carregando documentos de: {config.DOCUMENTS_PATH}")
    
    try:
        documents = doc_manager.load_documents_from_directory(
            config.DOCUMENTS_PATH,
            validate_curation=True
        )
    except Exception as e:
        logger.error(f"❌ Erro ao carregar documentos: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    if not documents:
        logger.error("❌ Nenhum documento carregado!")
        logger.info("💡 Verifique:")
        logger.info("   1. Se os PDFs estão na pasta documents/")
        logger.info("   2. Se os PDFs estão curados (documents_metadata.json)")
        logger.info("   3. Se os PDFs não estão corrompidos")
        
        if invalid_pdfs:
            logger.info(f"   4. {len(invalid_pdfs)} PDF(s) foram marcados como inválidos")
        
        return False
    
    logger.info(f"✓ {len(documents)} documentos carregados com sucesso")
    
    # 6. Processar documentos
    logger.info("⚙️ Processando documentos (chunking + metadados)...")
    
    try:
        processed_docs = doc_manager.process_documents(documents)
        logger.info(f"✓ {len(processed_docs)} chunks processados")
    except Exception as e:
        logger.error(f"❌ Erro ao processar documentos: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    if not processed_docs:
        logger.error("❌ Nenhum chunk processado!")
        return False
    
    # 7. Criar vector store
    logger.info("💾 Criando novo vector store...")
    
    try:
        doc_manager.create_vectorstore(processed_docs)
        logger.info("✓ Vector store criado com sucesso!")
    except Exception as e:
        logger.error(f"❌ Erro ao criar vector store: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    # 8. Verificar indexação
    try:
        vectorstore = doc_manager.load_vectorstore()
        
        if vectorstore:
            # Contar chunks
            collection = vectorstore._collection
            count = collection.count()
            
            logger.info(f"✓ Vector store carregado: {count} chunks indexados")
            
            if count != len(processed_docs):
                logger.warning(f"⚠️ Discrepância: {len(processed_docs)} processados, {count} indexados")
        else:
            logger.warning("⚠️ Não foi possível carregar vector store para verificação")
    
    except Exception as e:
        logger.warning(f"⚠️ Erro ao verificar indexação: {e}")
    
    # 9. Estatísticas finais
    logger.info("\n" + "=" * 80)
    logger.info("✅ REINDEXAÇÃO CONCLUÍDA COM SUCESSO!")
    logger.info("=" * 80)
    logger.info(f"📚 Documentos curados: {len(approved_docs)}")
    if invalid_pdfs:
        logger.info(f"⚠️ PDFs inválidos: {len(invalid_pdfs)}")
    logger.info(f"📄 Documentos carregados: {len(documents)}")
    logger.info(f"📦 Chunks processados: {len(processed_docs)}")
    logger.info(f"💾 Vector store: {config.VECTORSTORE_PATH}")
    logger.info("=" * 80)
    
    return True

def main():
    """Função principal"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Reindexação de documentos curados",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Exemplos de uso:
  python reindex_documents.py                    # Reindexar normalmente
  python reindex_documents.py --force            # Forçar recriação do vector store
  python reindex_documents.py --skip-validation  # Pular validação de PDFs
  python reindex_documents.py --force --skip-validation  # Reindex rápido
        """
    )
    parser.add_argument(
        '--force',
        action='store_true',
        help='Força deleção/renomeação do vector store existente'
    )
    parser.add_argument(
        '--skip-validation',
        action='store_true',
        help='Pula validação de PDFs (mais rápido, mas arriscado)'
    )
    
    args = parser.parse_args()
    
    try:
        success = reindex_documents(
            force=args.force,
            skip_validation=args.skip_validation
        )
        
        if success:
            logger.info("\n🎉 Pronto para usar!")
            logger.info("   Execute: streamlit run app.py")
            sys.exit(0)
        else:
            logger.error("\n❌ Reindexação falhou")
            logger.info("   Verifique os logs acima para detalhes")
            sys.exit(1)
    
    except KeyboardInterrupt:
        logger.info("\n⚠️ Operação cancelada pelo usuário")
        sys.exit(1)
    except Exception as e:
        logger.error(f"\n❌ Erro fatal: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()
