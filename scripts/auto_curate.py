# scripts/auto_curate.py
"""
Sistema de Curadoria Semi-Automática com Revisão Humana
Versão TCC: 1.0

Modos:
- DEVELOPMENT: Auto-aprova tudo (APENAS TESTES!)
- ASSISTED: Sugere classificação + revisão humana
- STRICT: Revisão manual completa
"""

import sys
import os
import re
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Tuple

# Adicionar raiz ao path
sys.path.insert(0, str(Path(__file__).parent.parent))

from document_curator import get_document_curator, CuratedDocument
import config

class AutoCurator:
    """
    Curador semi-automático com detecção de metadados
    """
    
    def __init__(self, mode: str = "ASSISTED"):
        """
        Args:
            mode: DEVELOPMENT | ASSISTED | STRICT
        """
        self.mode = mode
        self.curator = get_document_curator()
        
        # Padrões de detecção
        self.authority_patterns = {
            'ministério da saúde': ('Ministério da Saúde', 'A', 'diretriz_oficial'),
            'anvisa': ('ANVISA', 'A', 'diretriz_oficial'),
            'oms': ('OMS', 'A', 'diretriz_oficial'),
            'guia alimentar': ('Ministério da Saúde', 'A', 'diretriz_oficial'),
            'krause': ('Mahan & Raymond', 'B', 'livro_tecnico'),
            'mahan': ('Mahan & Raymond', 'B', 'livro_tecnico'),
            'nutrição esportiva': ('Diversos', 'B', 'livro_tecnico'),
            'nutrição aplicada': ('Diversos', 'B', 'livro_tecnico'),
            'ebook': ('Diversos', 'C', 'material_educativo'),
            'receita': ('Diversos', 'D', 'material_educativo')
        }
        
        print(f"🤖 AutoCurador inicializado (Modo: {mode})")
    
    def detect_metadata(self, filename: str) -> Dict:
        """
        Detecta metadados automaticamente via heurísticas
        
        Returns:
            Dict com metadados sugeridos
        """
        filename_lower = filename.lower()
        
        # Valores padrão
        metadata = {
            'filename': filename,
            'source_type': 'material_educativo',
            'evidence_level': 'D',
            'authority': 'Não identificado',
            'title': self._clean_title(filename),
            'year': self._extract_year(filename),
            'area': self._detect_area(filename),
            'confidence': 0.5  # Confiança da detecção
        }
        
        # Tentar identificar autoridade/tipo
        for pattern, (authority, evidence, source_type) in self.authority_patterns.items():
            if pattern in filename_lower:
                metadata['authority'] = authority
                metadata['evidence_level'] = evidence
                metadata['source_type'] = source_type
                metadata['confidence'] = 0.8
                break
        
        return metadata
    
    def _clean_title(self, filename: str) -> str:
        """Limpa nome do arquivo para gerar título"""
        # Remove extensão
        title = os.path.splitext(filename)[0]
        
        # Remove caracteres especiais
        title = re.sub(r'[_-]', ' ', title)
        
        # Capitaliza
        title = title.title()
        
        return title
    
    def _extract_year(self, filename: str) -> int:
        """Tenta extrair ano do nome do arquivo"""
        # Procurar padrão 20XX ou 19XX
        match = re.search(r'(19|20)\d{2}', filename)
        if match:
            return int(match.group(0))
        
        # Default: ano atual
        return datetime.now().year
    
    def _detect_area(self, filename: str) -> str:
        """Detecta área de nutrição"""
        filename_lower = filename.lower()
        
        if any(term in filename_lower for term in ['esportiva', 'exercício', 'atleta']):
            return 'nutrição_esportiva'
        elif any(term in filename_lower for term in ['clínica', 'hospitalar', 'terapia']):
            return 'nutrição_clínica'
        elif any(term in filename_lower for term in ['educação alimentar', 'ean', 'guia']):
            return 'educação_alimentar_nutricional'
        else:
            return 'nutrição_geral'
    
    def scan_and_suggest(self, documents_path: str) -> List[Tuple[str, Dict]]:
        """
        Escaneia pasta e sugere curadoria
        
        Returns:
            Lista de (filename, suggested_metadata)
        """
        doc_path = Path(documents_path)
        
        if not doc_path.exists():
            print(f"❌ Pasta não encontrada: {documents_path}")
            return []
        
        # Listar PDFs
        pdf_files = list(doc_path.glob("*.pdf"))
        
        print(f"\n📂 Escaneando: {documents_path}")
        print(f"📄 {len(pdf_files)} PDFs encontrados\n")
        
        suggestions = []
        
        for pdf_path in pdf_files:
            filename = pdf_path.name
            
            # Verificar se já está curado
            if self.curator.is_approved(filename):
                print(f"✅ {filename} (já curado)")
                continue
            
            # Detectar metadados
            metadata = self.detect_metadata(filename)
            suggestions.append((filename, metadata))
            
            # Mostrar sugestão
            confidence_icon = "🟢" if metadata['confidence'] >= 0.8 else "🟡"
            print(f"{confidence_icon} {filename}")
            print(f"   Sugestão: {metadata['source_type']} | Evidência: {metadata['evidence_level']}")
            print(f"   Autoridade: {metadata['authority']}")
            print(f"   Área: {metadata['area']}")
            print()
        
        return suggestions
    
    def process_suggestions(self, suggestions: List[Tuple[str, Dict]], approved_by: str = "AutoCurator"):
        """
        Processa sugestões de acordo com o modo
        """
        if self.mode == "DEVELOPMENT":
            print("🚀 MODO DEVELOPMENT: Auto-aprovando TUDO (NÃO USE EM PRODUÇÃO!)\n")
            return self._auto_approve_all(suggestions, approved_by)
        
        elif self.mode == "ASSISTED":
            print("🔍 MODO ASSISTED: Revisão interativa\n")
            return self._interactive_review(suggestions, approved_by)
        
        else:  # STRICT
            print("📝 MODO STRICT: Curadoria manual completa\n")
            print("Use: python scripts/curate_documents.py")
            return 0
    
    def _auto_approve_all(self, suggestions: List[Tuple[str, Dict]], approved_by: str) -> int:
        """⚠️ Auto-aprova TUDO - APENAS PARA DESENVOLVIMENTO!"""
        approved_count = 0
        
        for filename, metadata in suggestions:
            doc = CuratedDocument(
                filename=filename,
                source_type=metadata['source_type'],
                evidence_level=metadata['evidence_level'],
                authority=metadata['authority'],
                title=metadata['title'],
                year=metadata['year'],
                area=metadata['area'],
                approved_by=f"{approved_by} (AUTO)",
                approval_date=datetime.now().strftime("%Y-%m-%d"),
                description=f"Auto-curado em modo DEVELOPMENT (confiança: {metadata['confidence']:.0%})",
                tags=['auto-curated', 'development']
            )
            
            if self.curator.add_curated_document(doc):
                approved_count += 1
                print(f"✅ {filename} auto-aprovado")
        
        print(f"\n⚠️ ATENÇÃO: {approved_count} documentos auto-aprovados SEM REVISÃO!")
        print("⚠️ NÃO USE ESTE MODO PARA O TCC FINAL!")
        
        return approved_count
    
    def _interactive_review(self, suggestions: List[Tuple[str, Dict]], approved_by: str) -> int:
        """Revisão interativa com sugestões"""
        approved_count = 0
        
        for i, (filename, metadata) in enumerate(suggestions, 1):
            print("=" * 80)
            print(f"📄 Documento {i}/{len(suggestions)}: {filename}")
            print("=" * 80)
            print(f"Sugestão automática (confiança: {metadata['confidence']:.0%}):")
            print(f"  • Tipo: {metadata['source_type']}")
            print(f"  • Evidência: {metadata['evidence_level']}")
            print(f"  • Autoridade: {metadata['authority']}")
            print(f"  • Título: {metadata['title']}")
            print(f"  • Ano: {metadata['year']}")
            print(f"  • Área: {metadata['area']}")
            print()
            
            print("Opções:")
            print("  1. Aceitar sugestão")
            print("  2. Editar metadados")
            print("  3. Pular este documento")
            print("  4. Sair")
            
            choice = input("\nEscolha (1-4): ").strip()
            
            if choice == "1":
                # Aceitar sugestão
                description = input("Descrição breve (Enter para padrão): ").strip()
                if not description:
                    description = f"Documento curado com assistência (confiança: {metadata['confidence']:.0%})"
                
                doc = CuratedDocument(
                    filename=filename,
                    source_type=metadata['source_type'],
                    evidence_level=metadata['evidence_level'],
                    authority=metadata['authority'],
                    title=metadata['title'],
                    year=metadata['year'],
                    area=metadata['area'],
                    approved_by=approved_by,
                    approval_date=datetime.now().strftime("%Y-%m-%d"),
                    description=description,
                    tags=['assisted-curation']
                )
                
                if self.curator.add_curated_document(doc):
                    approved_count += 1
                    print(f"✅ {filename} aprovado!\n")
            
            elif choice == "2":
                # Editar metadados
                doc = self._edit_metadata_interactive(filename, metadata, approved_by)
                if doc and self.curator.add_curated_document(doc):
                    approved_count += 1
                    print(f"✅ {filename} aprovado com edições!\n")
            
            elif choice == "3":
                print(f"⏭️ Pulando {filename}\n")
                continue
            
            elif choice == "4":
                print("\n👋 Saindo...")
                break
            
            else:
                print("❌ Opção inválida, pulando...\n")
        
        return approved_count
    
    def _edit_metadata_interactive(self, filename: str, suggested: Dict, approved_by: str) -> Optional[CuratedDocument]:
        """Permite edição interativa dos metadados"""
        print("\n✏️ EDIÇÃO DE METADADOS")
        print("(Pressione Enter para manter sugestão)")
        
        # Tipo de fonte
        print(f"\nTipos disponíveis: {', '.join(config.ACCEPTED_SOURCE_TYPES)}")
        source_type = input(f"Tipo [{suggested['source_type']}]: ").strip() or suggested['source_type']
        
        # Evidência
        print(f"\nNíveis: A (mais alto) a D")
        evidence_level = input(f"Evidência [{suggested['evidence_level']}]: ").strip().upper() or suggested['evidence_level']
        
        # Autoridade
        authority = input(f"Autoridade [{suggested['authority']}]: ").strip() or suggested['authority']
        
        # Título
        title = input(f"Título [{suggested['title']}]: ").strip() or suggested['title']
        
        # Ano
        year_input = input(f"Ano [{suggested['year']}]: ").strip()
        year = int(year_input) if year_input else suggested['year']
        
        # Área
        print(f"\nÁreas: nutrição_geral, nutrição_esportiva, nutrição_clínica, EAN")
        area = input(f"Área [{suggested['area']}]: ").strip() or suggested['area']
        
        # Descrição
        description = input("Descrição: ").strip()
        
        # Criar documento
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
            tags=['manually-reviewed', 'assisted-curation']
        )
        
        return doc

def main():
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Curadoria semi-automática de documentos",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Modos:
  DEVELOPMENT  Auto-aprova tudo (⚠️ APENAS TESTES!)
  ASSISTED     Sugestões + revisão humana (✅ Recomendado)
  STRICT       Curadoria manual completa (✅✅ TCC final)
        """
    )
    
    parser.add_argument(
        '--mode',
        choices=['DEVELOPMENT', 'ASSISTED', 'STRICT'],
        default='ASSISTED',
        help='Modo de curadoria (padrão: ASSISTED)'
    )
    
    parser.add_argument(
        '--path',
        default='./documents',
        help='Caminho da pasta de documentos (padrão: ./documents)'
    )
    
    parser.add_argument(
        '--approved-by',
        default='TCC Coordinator',
        help='Nome do aprovador (padrão: TCC Coordinator)'
    )
    
    args = parser.parse_args()
    
    # Inicializar curador
    auto_curator = AutoCurator(mode=args.mode)
    
    # Escanear e sugerir
    suggestions = auto_curator.scan_and_suggest(args.path)
    
    if not suggestions:
        print("\n✅ Todos os documentos já estão curados!")
        return 0
    
    # Processar sugestões
    approved = auto_curator.process_suggestions(suggestions, args.approved_by)
    
    print("\n" + "=" * 80)
    print(f"✅ CURADORIA CONCLUÍDA")
    print("=" * 80)
    print(f"📊 {approved} documentos aprovados")
    print(f"📋 Total de documentos curados: {len(auto_curator.curator.get_approved_files())}")
    print("\n💡 Próximo passo: python reindex_documents.py --force")
    print("=" * 80)
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
