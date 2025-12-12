# scripts/curate_documents.py
"""
Script Interativo para Curadoria de Documentos
Versão TCC: 1.0
"""

import sys
from pathlib import Path
from datetime import datetime

# Adicionar diretório raiz ao path
sys.path.insert(0, str(Path(__file__).parent.parent))

from document_curator import get_document_curator, CuratedDocument
import config

def interactive_curation():
    """Interface interativa para curadoria"""
    print("=" * 80)
    print("📚 SISTEMA DE CURADORIA DE DOCUMENTOS CIENTÍFICOS")
    print("=" * 80)
    
    curator = get_document_curator()
    
    while True:
        print("\n🔹 MENU:")
        print("1. Adicionar novo documento")
        print("2. Listar documentos curados")
        print("3. Criar curadoria de exemplo")
        print("4. Sair")
        
        choice = input("\nEscolha uma opção: ").strip()
        
        if choice == "1":
            add_document(curator)
        elif choice == "2":
            list_documents(curator)
        elif choice == "3":
            curator.create_sample_curation()
            print("✅ Curadoria de exemplo criada!")
        elif choice == "4":
            print("👋 Até logo!")
            break
        else:
            print("❌ Opção inválida!")

def add_document(curator):
    """Adiciona documento interativamente"""
    print("\n📝 ADICIONAR NOVO DOCUMENTO")
    print("-" * 40)
    
    filename = input("Nome do arquivo (ex: guia_alimentar.pdf): ").strip()
    
    print("\nTipos de fonte disponíveis:")
    for i, source_type in enumerate(config.ACCEPTED_SOURCE_TYPES, 1):
        print(f"  {i}. {source_type}")
    
    source_type_idx = int(input("Escolha o tipo (número): ")) - 1
    source_type = config.ACCEPTED_SOURCE_TYPES[source_type_idx]
    
    print("\nNíveis de evidência:")
    for level, info in config.EVIDENCE_LEVELS.items():
        print(f"  {level}: {info['name']}")
    
    evidence_level = input("Escolha o nível (A/B/C/D): ").strip().upper()
    
    authority = input("Instituição/Autor: ").strip()
    title = input("Título completo: ").strip()
    year = int(input("Ano de publicação: ").strip())
    
    print("\nÁreas disponíveis:")
    areas = ['nutrição_geral', 'nutrição_esportiva', 'nutrição_clínica', 'EAN']
    for i, area in enumerate(areas, 1):
        print(f"  {i}. {area}")
    
    area_idx = int(input("Escolha a área (número): ")) - 1
    area = areas[area_idx]
    
    approved_by = input("Aprovado por (seu nome): ").strip()
    description = input("Descrição breve: ").strip()
    tags = input("Tags (separadas por vírgula): ").strip().split(',')
    tags = [t.strip() for t in tags]
    
    # Criar documento curado
    doc = CuratedDocument(
        filename=filename,
        source_type=source_type,
        evidence_level=evidence_level,
        authority=authority,
        title=title,
        year=year,
        area=area,
        approved_by=approved_by,
        approval_date=datetime.now().strftime("%Y-%m-%d"),
        description=description,
        tags=tags
    )
    
    if curator.add_curated_document(doc):
        print("\n✅ Documento adicionado à lista de curadoria!")
        print(f"📄 {title}")
        print(f"   Tipo: {source_type} | Evidência: {evidence_level}")
    else:
        print("\n❌ Erro ao adicionar documento!")

def list_documents(curator):
    """Lista documentos curados"""
    approved = curator.get_approved_files()
    
    if not approved:
        print("\n⚠️ Nenhum documento curado encontrado!")
        return
    
    print(f"\n📚 DOCUMENTOS CURADOS ({len(approved)}):")
    print("-" * 80)
    
    for filename in approved:
        metadata = curator.get_metadata(filename)
        if metadata:
            print(f"\n📄 {metadata['title']}")
            print(f"   Arquivo: {filename}")
            print(f"   Tipo: {metadata['source_type']} | Evidência: {metadata['evidence_level']}")
            print(f"   Autoridade: {metadata['authority']}")
            print(f"   Ano: {metadata['year']} | Área: {metadata['area']}")
            print(f"   Aprovado por: {metadata['approved_by']} em {metadata['approval_date']}")

if __name__ == "__main__":
    interactive_curation()
