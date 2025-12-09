# reindex_documents.py
"""
Script para reindexar documentos com novo modelo de embeddings
"""
import os
import shutil
import logging
from pathlib import Path

import config
from document_manager import DocumentManager

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def reindex_all():
    """Reindexar todos os documentos"""
    
    print("\n" + "="*80)
    print("🔄 REINDEXAÇÃO DE DOCUMENTOS")
    print("="*80)
    
    # Passo 1: Deletar vectorstore antigo
    vectorstore_path = Path(config.VECTORSTORE_PATH)
    
    if vectorstore_path.exists():
        print(f"\n🗑️  Deletando vectorstore antigo: {vectorstore_path}")
        try:
            shutil.rmtree(vectorstore_path)
            print("   ✓ Vectorstore deletado")
        except Exception as e:
            print(f"   ⚠️  Erro ao deletar: {e}")
            print("   Continuando...")
    else:
        print(f"\n📁 Vectorstore não existe ainda: {vectorstore_path}")
    
    # Passo 2: Verificar se há documentos
    docs_path = Path(config.DOCUMENTS_PATH)
    
    if not docs_path.exists():
        print(f"\n❌ Pasta de documentos não encontrada: {docs_path}")
        print("   Crie a pasta e adicione arquivos PDF/TXT")
        return False
    
    # Contar arquivos
    pdf_files = list(docs_path.glob("**/*.pdf"))
    txt_files = list(docs_path.glob("**/*.txt"))
    total_files = len(pdf_files) + len(txt_files)
    
    print(f"\n📚 Documentos encontrados:")
    print(f"   PDFs: {len(pdf_files)}")
    print(f"   TXTs: {len(txt_files)}")
    print(f"   Total: {total_files}")
    
    if total_files == 0:
        print("\n❌ Nenhum documento encontrado!")
        print(f"   Adicione arquivos PDF ou TXT em: {docs_path}")
        return False
    
    # Listar arquivos
    print("\n📄 Arquivos:")
    for pdf in pdf_files[:5]:  # Mostrar até 5
        print(f"   - {pdf.name}")
    if len(pdf_files) > 5:
        print(f"   ... e mais {len(pdf_files) - 5} arquivos")
    
    # Passo 3: Criar novo DocumentManager
    print(f"\n🔨 Inicializando DocumentManager...")
    try:
        manager = DocumentManager(
            api_key=config.GEMINI_API_KEY,
            vectorstore_path=str(vectorstore_path)
        )
        print("   ✓ DocumentManager inicializado")
    except Exception as e:
        print(f"   ❌ Erro: {e}")
        return False
    
    # Passo 4: Carregar documentos
    print(f"\n📂 Carregando documentos de: {docs_path}")
    try:
        documents = manager.load_documents_from_directory(str(docs_path))
        print(f"   ✓ {len(documents)} documentos carregados")
    except Exception as e:
        print(f"   ❌ Erro ao carregar: {e}")
        return False
    
    if not documents:
        print("   ❌ Nenhum documento foi carregado!")
        return False
    
    # Passo 5: Processar documentos
    print(f"\n⚙️  Processando documentos em chunks...")
    try:
        processed_docs = manager.process_documents(documents)
        print(f"   ✓ {len(processed_docs)} chunks criados")
        
        # Estatísticas
        avg_size = sum(len(d.page_content) for d in processed_docs) / len(processed_docs)
        print(f"   📊 Tamanho médio: {avg_size:.0f} caracteres")
    except Exception as e:
        print(f"   ❌ Erro ao processar: {e}")
        return False
    
    # Passo 6: Criar vectorstore
    print(f"\n🔨 Criando vectorstore com novo modelo de embeddings...")
    print(f"   Modelo: neuralmind/bert-base-portuguese-cased")
    print(f"   Isso pode levar alguns minutos...")
    
    try:
        vectorstore = manager.create_vectorstore(processed_docs)
        print(f"   ✓ Vectorstore criado com sucesso!")
    except Exception as e:
        print(f"   ❌ Erro ao criar vectorstore: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    # Passo 7: Verificar indexação
    print(f"\n✅ Verificando indexação...")
    try:
        stats = manager.get_document_stats()
        print(f"   Total de chunks indexados: {stats['total_chunks']}")
        print(f"   Status: {stats['status']}")
    except Exception as e:
        print(f"   ⚠️  Erro ao verificar: {e}")
    
    # Passo 8: Teste rápido
    print(f"\n🧪 Teste rápido de busca...")
    try:
        test_query = "alimentação saudável"
        results = manager.search_documents(test_query, k=3)
        
        if results:
            print(f"   ✓ Busca funcionando! {len(results)} resultados para '{test_query}'")
            print(f"\n   📄 Melhor resultado:")
            doc, score = results[0]
            print(f"      Score: {score:.0%}")
            print(f"      Preview: {doc.page_content[:150]}...")
        else:
            print(f"   ⚠️  Nenhum resultado encontrado para '{test_query}'")
    except Exception as e:
        print(f"   ⚠️  Erro no teste: {e}")
    
    print("\n" + "="*80)
    print("✅ REINDEXAÇÃO CONCLUÍDA COM SUCESSO!")
    print("="*80)
    print("\nAgora execute: python test_fase1.py")
    
    return True


if __name__ == "__main__":
    success = reindex_all()
    
    if not success:
        print("\n❌ Reindexação falhou. Verifique os erros acima.")
        exit(1)
    
    exit(0)
