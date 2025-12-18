# document_curator.py
"""
Sistema Avançado de Curadoria de Documentos Científicos
Versão TCC: 2.0 - Com Extração Automática de Metadados e Pré-processamento
"""

import json
import logging
from pathlib import Path
from typing import Dict, List, Optional
from datetime import datetime
from dataclasses import dataclass, asdict

import config
from metadata_extractor import MetadataExtractor
from document_preprocessor import DocumentPreprocessor

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class DocumentMetadata:
    """Metadados estruturados de um documento curado"""
    filename: str
    title: str
    author: str
    year: str
    evidence_level: str  # A, B, C, D
    area: str  # nutrição_geral, nutrição_esportiva, etc.
    authority: str  # Instituição/Editora
    source_type: str  # book, article, guideline, thesis
    language: str  # pt, en
    num_pages: int
    processed_pages: int
    extraction_quality: float  # 0.0 a 1.0
    isbn: Optional[str] = None
    doi: Optional[str] = None
    document_type: Optional[str] = None
    publisher: Optional[str] = None
    edition: Optional[str] = None
    curator: str = "Manual"
    approval_date: str = ""
    notes: str = ""
    
    def __post_init__(self):
        """Validação e normalização após inicialização"""
        if not self.approval_date:
            self.approval_date = datetime.now().isoformat()
        
        # Validar evidence_level
        if self.evidence_level not in ['A', 'B', 'C', 'D']:
            logger.warning(f"⚠️ Nível de evidência inválido: {self.evidence_level}. Usando 'D'")
            self.evidence_level = 'D'
        
        # Normalizar área
        valid_areas = [
            'nutrição_geral',
            'nutrição_esportiva',
            'nutrição_clínica',
            'educação_alimentar_nutricional'
        ]
        if self.area not in valid_areas:
            logger.warning(f"⚠️ Área inválida: {self.area}. Usando 'nutrição_geral'")
            self.area = 'nutrição_geral'

class DocumentCurator:
    """
    Sistema de curadoria de documentos científicos
    
    Funcionalidades:
    - Aprovação manual de documentos
    - Extração automática de metadados
    - Pré-processamento inteligente
    - Validação de qualidade
    - Gerenciamento de metadados
    """
    
    # Mapeamento de scores de evidência
    EVIDENCE_SCORES = {
        'A': 1.0,  # Guidelines oficiais, revisões sistemáticas
        'B': 0.8,  # Livros acadêmicos, artigos revisados por pares
        'C': 0.6,  # Teses, dissertações
        'D': 0.4   # Outros documentos
    }
    
    # Áreas temáticas disponíveis
    AREAS = {
        'nutrição_geral': 'Nutrição Geral',
        'nutrição_esportiva': 'Nutrição Esportiva',
        'nutrição_clínica': 'Nutrição Clínica',
        'educação_alimentar_nutricional': 'Educação Alimentar e Nutricional'
    }
    
    def __init__(self, metadata_file: str = "documents_metadata.json"):
        """
        Inicializa curador de documentos
        
        Args:
            metadata_file: Arquivo JSON para armazenar metadados
        """
        self.metadata_file = Path(metadata_file)
        self.approved_docs: Dict[str, Dict] = {}
        self.metadata_extractor = MetadataExtractor()
        self.preprocessor = DocumentPreprocessor()
        
        # Carregar metadados existentes
        self.load_metadata()
        
        logger.info(f"📚 DocumentCurator inicializado")
        logger.info(f"   Documentos aprovados: {len(self.approved_docs)}")
    
    def load_metadata(self):
        """Carrega metadados de documentos aprovados"""
        if self.metadata_file.exists():
            try:
                with open(self.metadata_file, 'r', encoding='utf-8') as f:
                    self.approved_docs = json.load(f)
                logger.info(f"✓ {len(self.approved_docs)} documentos curados carregados")
            except Exception as e:
                logger.error(f"❌ Erro ao carregar metadados: {e}")
                self.approved_docs = {}
        else:
            logger.info("ℹ️ Nenhum arquivo de metadados encontrado. Criando novo.")
            self.approved_docs = {}
    
    def save_metadata(self):
        """Salva metadados de documentos aprovados"""
        try:
            # Garantir que o diretório existe
            self.metadata_file.parent.mkdir(parents=True, exist_ok=True)
            
            with open(self.metadata_file, 'w', encoding='utf-8') as f:
                json.dump(self.approved_docs, f, indent=2, ensure_ascii=False)
            
            logger.info(f"✓ Metadados salvos: {self.metadata_file}")
        except Exception as e:
            logger.error(f"❌ Erro ao salvar metadados: {e}")
    
    def approve_document(
        self,
        filename: str,
        title: str,
        author: str,
        year: str,
        evidence_level: str,
        area: str,
        authority: str = "N/A",
        source_type: str = "book",
        notes: str = ""
    ) -> bool:
        """
        Aprova um documento manualmente
        
        Args:
            filename: Nome do arquivo PDF
            title: Título do documento
            author: Autor(es)
            year: Ano de publicação
            evidence_level: Nível de evidência (A, B, C, D)
            area: Área temática
            authority: Autoridade/Instituição
            source_type: Tipo de fonte
            notes: Notas adicionais
        
        Returns:
            True se aprovação bem-sucedida
        """
        pdf_path = Path(config.DOCUMENTS_PATH) / filename
        
        if not pdf_path.exists():
            logger.error(f"❌ Arquivo não encontrado: {filename}")
            return False
        
        # Criar metadados básicos
        metadata = {
            'filename': filename,
            'title': title,
            'author': author,
            'year': year,
            'evidence_level': evidence_level.upper(),
            'evidence_score': self.EVIDENCE_SCORES.get(evidence_level.upper(), 0.4),
            'area': area,
            'authority': authority,
            'source_type': source_type,
            'language': 'pt',  # Padrão
            'curator': 'Manual',
            'approval_date': datetime.now().isoformat(),
            'notes': notes
        }
        
        # Adicionar à lista de aprovados
        self.approved_docs[filename] = metadata
        
        # Salvar
        self.save_metadata()
        
        logger.info(f"✅ Documento aprovado: {filename}")
        logger.info(f"   Título: {title}")
        logger.info(f"   Nível de Evidência: {evidence_level}")
        
        return True
    
    def curate_with_auto_metadata(self, filename: str, override: bool = False) -> bool:
        """
        Curadoria automática com extração de metadados
        
        Args:
            filename: Nome do arquivo PDF
            override: Se True, sobrescreve curadoria existente
        
        Returns:
            True se curadoria foi bem-sucedida
        """
        # Verificar se já foi curado
        if filename in self.approved_docs and not override:
            logger.info(f"ℹ️ Documento já curado: {filename}")
            return True
        
        pdf_path = Path(config.DOCUMENTS_PATH) / filename
        
        if not pdf_path.exists():
            logger.error(f"❌ Arquivo não encontrado: {filename}")
            return False
        
        logger.info(f"🔍 Curadoria automática: {filename}")
        
        try:
            # 1. Extrair metadados automaticamente
            logger.info("   📋 Extraindo metadados...")
            metadata = self.metadata_extractor.extract_from_pdf(str(pdf_path))
            
            # 2. Pré-processar documento
            logger.info("   🔧 Pré-processando documento...")
            documents, stats = self.preprocessor.process_pdf(str(pdf_path))
            
            # 3. Validar qualidade
            if stats['processed_pages'] < 5:
                logger.warning(f"⚠️ Documento com poucas páginas válidas: {stats['processed_pages']}")
                logger.warning("   Considere revisão manual")
            
            # 4. Criar entrada de curadoria
            curator_metadata = {
                'filename': filename,
                'title': self._extract_title(metadata, filename),
                'author': self._extract_author(metadata),
                'year': self._extract_year(metadata),
                'document_type': metadata.get('document_type', 'unknown'),
                'language': metadata.get('language', 'pt'),
                'evidence_level': self._infer_evidence_level(metadata),
                'evidence_score': self.EVIDENCE_SCORES.get(
                    self._infer_evidence_level(metadata), 0.4
                ),
                'area': self._infer_area(metadata, documents),
                'authority': self._extract_authority(metadata),
                'source_type': metadata.get('document_type', 'book'),
                'num_pages': metadata.get('num_pages', stats['total_pages']),
                'processed_pages': stats['processed_pages'],
                'extraction_quality': self._calculate_quality_score(stats),
                'isbn': metadata.get('isbn'),
                'doi': metadata.get('doi'),
                'publisher': metadata.get('editora', metadata.get('publisher')),
                'edition': metadata.get('edicao', metadata.get('edition')),
                'file_size_mb': metadata.get('file_size_mb', 0),
                'approval_date': datetime.now().isoformat(),
                'curator': 'AutoCurator v2.0',
                'notes': f"Curadoria automática. Qualidade: {self._calculate_quality_score(stats):.0%}"
            }
            
            # 5. Salvar
            self.approved_docs[filename] = curator_metadata
            self.save_metadata()
            
            logger.info(f"✅ Curadoria automática concluída para: {filename}")
            logger.info(f"   Título: {curator_metadata['title']}")
            logger.info(f"   Autor: {curator_metadata['author']}")
            logger.info(f"   Ano: {curator_metadata['year']}")
            logger.info(f"   Nível: {curator_metadata['evidence_level']} (score: {curator_metadata['evidence_score']})")
            logger.info(f"   Área: {self.AREAS.get(curator_metadata['area'], curator_metadata['area'])}")
            logger.info(f"   Páginas: {curator_metadata['processed_pages']}/{curator_metadata['num_pages']}")
            logger.info(f"   Qualidade: {curator_metadata['extraction_quality']:.0%}")
            
            return True
        
        except Exception as e:
            logger.error(f"❌ Erro na curadoria automática: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def auto_curate_batch(self, pdf_files: Optional[List[str]] = None, override: bool = False) -> Dict:
        """
        Curadoria automática em lote
        
        Args:
            pdf_files: Lista de arquivos PDF (None = todos os PDFs na pasta)
            override: Se True, sobrescreve curadoria existente
        
        Returns:
            Dict com estatísticas
        """
        # Se não especificado, pegar todos os PDFs
        if pdf_files is None:
            doc_path = Path(config.DOCUMENTS_PATH)
            pdf_files = [f.name for f in doc_path.glob("*.pdf")]
        
        results = {
            'total': len(pdf_files),
            'success': 0,
            'failed': 0,
            'skipped': 0,
            'files_processed': []
        }
        
        logger.info(f"🚀 Iniciando curadoria em lote de {results['total']} arquivos...")
        
        for i, filename in enumerate(pdf_files, 1):
            logger.info(f"\n[{i}/{results['total']}] Processando: {filename}")
            
            # Verificar se já foi curado
            if filename in self.approved_docs and not override:
                logger.info(f"⏭️  Já curado (use override=True para reprocessar)")
                results['skipped'] += 1
                continue
            
            # Curar
            if self.curate_with_auto_metadata(filename, override=override):
                results['success'] += 1
                results['files_processed'].append(filename)
            else:
                results['failed'] += 1
        
        logger.info(f"\n{'='*80}")
        logger.info(f"✓ CURADORIA EM LOTE CONCLUÍDA")
        logger.info(f"{'='*80}")
        logger.info(f"Total de arquivos: {results['total']}")
        logger.info(f"✅ Sucesso: {results['success']}")
        logger.info(f"❌ Falhas: {results['failed']}")
        logger.info(f"⏭️  Ignorados: {results['skipped']}")
        logger.info(f"{'='*80}")
        
        return results
    
    def _extract_title(self, metadata: Dict, fallback: str) -> str:
        """Extrai título dos metadados"""
        title = metadata.get('title') or metadata.get('titulo')
        
        if not title:
            # Usar nome do arquivo como fallback
            title = fallback.replace('.pdf', '').replace('_', ' ').title()
        
        return title[:200]  # Limitar tamanho
    
    def _extract_author(self, metadata: Dict) -> str:
        """Extrai autor dos metadados"""
        author = metadata.get('author') or metadata.get('autor')
        
        if not author:
            return 'Desconhecido'
        
        return author[:100]  # Limitar tamanho
    
    def _extract_year(self, metadata: Dict) -> str:
        """Extrai ano dos metadados"""
        year = metadata.get('year') or metadata.get('ano')
        
        if not year:
            return 'N/A'
        
        return str(year)
    
    def _extract_authority(self, metadata: Dict) -> str:
        """Extrai autoridade/instituição dos metadados"""
        authority = (
            metadata.get('publisher') or 
            metadata.get('editora') or 
            metadata.get('creator') or
            'N/A'
        )
        
        return authority[:100]
    
    def _infer_evidence_level(self, metadata: Dict) -> str:
        """
        Infere nível de evidência baseado em metadados
        
        Níveis:
        - A: Guidelines oficiais, consensos, revisões sistemáticas
        - B: Livros acadêmicos, artigos peer-reviewed
        - C: Teses, dissertações, capítulos de livro
        - D: Outros documentos
        """
        doc_type = metadata.get('document_type', 'unknown')
        title = str(metadata.get('title', '')).lower()
        authority = str(metadata.get('publisher', '')).lower()
        
        # Nível A: Guidelines e documentos oficiais
        if doc_type == 'guideline':
            return 'A'
        
        if any(word in title for word in ['guideline', 'diretriz', 'consenso', 'position stand']):
            return 'A'
        
        if any(org in authority for org in ['ministério', 'who', 'oms', 'fao', 'anvisa']):
            return 'A'
        
        # Nível B: Livros e artigos científicos
        if doc_type in ['book', 'article']:
            return 'B'
        
        if any(word in authority for word in ['editora', 'publisher', 'press']):
            return 'B'
        
        # Nível C: Teses e dissertações
        if doc_type == 'thesis':
            return 'C'
        
        if any(word in title for word in ['tese', 'dissertação', 'thesis', 'dissertation']):
            return 'C'
        
        # Nível D: Outros
        return 'D'
    
    def _infer_area(self, metadata: Dict, documents: List) -> str:
        """
        Infere área temática baseado no conteúdo
        
        Args:
            metadata: Metadados do documento
            documents: Documentos pré-processados
        
        Returns:
            Área temática
        """
        # Criar amostra de texto do título + conteúdo
        title = str(metadata.get('title', '')).lower()
        subject = str(metadata.get('subject', '')).lower()
        
        sample_text = title + ' ' + subject
        
        # Adicionar amostra do conteúdo
        if documents:
            sample_text += ' ' + ' '.join(
                doc.page_content[:500] for doc in documents[:3]
            ).lower()
        
        # Palavras-chave por área
        keywords = {
            'nutrição_esportiva': [
                'esporte', 'atleta', 'performance', 'exercício', 'treino',
                'competição', 'sport', 'athlete', 'training', 'performance',
                'suplemento', 'supplement', 'ergogênico'
            ],
            'nutrição_clínica': [
                'clínica', 'clínico', 'doença', 'patologia', 'tratamento',
                'paciente', 'hospital', 'clinical', 'disease', 'patient',
                'therapy', 'terapia', 'diagnóstico', 'dietoterapia'
            ],
            'educação_alimentar_nutricional': [
                'educação', 'alimentar', 'guia', 'população', 'hábitos',
                'comportamento', 'education', 'guide', 'habits', 'behavior',
                'dietary', 'alimentação saudável', 'healthy eating'
            ]
        }
        
        # Contar matches para cada área
        scores = {}
        for area, words in keywords.items():
            score = sum(1 for word in words if word in sample_text)
            scores[area] = score
        
        # Retornar área com maior score
        if max(scores.values()) > 0:
            return max(scores, key=scores.get)
        
        # Fallback: nutrição geral
        return 'nutrição_geral'
    
    def _calculate_quality_score(self, stats: Dict) -> float:
        """
        Calcula score de qualidade da extração
        
        Args:
            stats: Estatísticas do pré-processamento
        
        Returns:
            Score de 0.0 a 1.0
        """
        if stats['total_pages'] == 0:
            return 0.0
        
        # Proporção de páginas processadas (peso 60%)
        page_ratio = stats['processed_pages'] / stats['total_pages']
        
        # Penalizar se muitas páginas foram descartadas (peso 30%)
        non_relevant_ratio = stats.get('non_relevant_pages', 0) / stats['total_pages']
        quality_penalty = 1 - (non_relevant_ratio * 0.5)
        
        # Bonus se muito texto foi extraído (peso 10%)
        text_length = stats.get('extracted_text_length', 0)
        text_bonus = min(text_length / 100000, 1.0)  # 100k chars = bonus máximo
        
        # Calcular score final
        score = (page_ratio * 0.6) + (quality_penalty * 0.3) + (text_bonus * 0.1)
        
        return min(max(score, 0.0), 1.0)
    
    def get_approved_files(self) -> List[str]:
        """Retorna lista de arquivos aprovados"""
        return list(self.approved_docs.keys())
    
    def get_metadata(self, filename: str) -> Optional[Dict]:
        """Retorna metadados de um arquivo específico"""
        return self.approved_docs.get(filename)
    
    def is_approved(self, filename: str) -> bool:
        """Verifica se um arquivo está aprovado"""
        return filename in self.approved_docs
    
    def remove_approval(self, filename: str) -> bool:
        """Remove aprovação de um documento"""
        if filename in self.approved_docs:
            del self.approved_docs[filename]
            self.save_metadata()
            logger.info(f"✓ Aprovação removida: {filename}")
            return True
        return False
    
    def get_stats(self) -> Dict:
        """Retorna estatísticas dos documentos curados"""
        if not self.approved_docs:
            return {
                'total_documents': 0,
                'by_evidence_level': {},
                'by_area': {},
                'by_language': {},
                'avg_quality': 0.0
            }
        
        stats = {
            'total_documents': len(self.approved_docs),
            'by_evidence_level': {},
            'by_area': {},
            'by_language': {},
            'by_source_type': {},
            'avg_quality': 0.0,
            'total_pages': 0,
            'processed_pages': 0
        }
        
        qualities = []
        
        for doc in self.approved_docs.values():
            # Nível de evidência
            level = doc.get('evidence_level', 'D')
            stats['by_evidence_level'][level] = stats['by_evidence_level'].get(level, 0) + 1
            
            # Área
            area = doc.get('area', 'nutrição_geral')
            stats['by_area'][area] = stats['by_area'].get(area, 0) + 1
            
            # Idioma
            lang = doc.get('language', 'unknown')
            stats['by_language'][lang] = stats['by_language'].get(lang, 0) + 1
            
            # Tipo de fonte
            source_type = doc.get('source_type', 'unknown')
            stats['by_source_type'][source_type] = stats['by_source_type'].get(source_type, 0) + 1
            
            # Qualidade
            quality = doc.get('extraction_quality', 0)
            if quality > 0:
                qualities.append(quality)
            
            # Páginas
            stats['total_pages'] += doc.get('num_pages', 0)
            stats['processed_pages'] += doc.get('processed_pages', 0)
        
        # Calcular qualidade média
        if qualities:
            stats['avg_quality'] = sum(qualities) / len(qualities)
        
        return stats
    
    def print_stats(self):
        """Imprime estatísticas formatadas"""
        stats = self.get_stats()
        
        print("\n" + "="*80)
        print("📊 ESTATÍSTICAS DE DOCUMENTOS CURADOS")
        print("="*80)
        
        print(f"\n📚 Total de documentos: {stats['total_documents']}")
        
        if stats['total_documents'] > 0:
            print(f"\n📄 Por Nível de Evidência:")
            for level, count in sorted(stats['by_evidence_level'].items()):
                percentage = (count / stats['total_documents']) * 100
                print(f"   {level}: {count:3d} ({percentage:5.1f}%)")
            
            print(f"\n🏷️  Por Área Temática:")
            for area, count in sorted(stats['by_area'].items()):
                area_name = self.AREAS.get(area, area)
                percentage = (count / stats['total_documents']) * 100
                print(f"   {area_name:40s}: {count:3d} ({percentage:5.1f}%)")
            
            print(f"\n🌐 Por Idioma:")
            for lang, count in stats['by_language'].items():
                percentage = (count / stats['total_documents']) * 100
                print(f"   {lang}: {count:3d} ({percentage:5.1f}%)")
            
            print(f"\n📖 Por Tipo de Fonte:")
            for source_type, count in stats['by_source_type'].items():
                percentage = (count / stats['total_documents']) * 100
                print(f"   {source_type:20s}: {count:3d} ({percentage:5.1f}%)")
            
            print(f"\n📊 Qualidade:")
            print(f"   Qualidade média de extração: {stats['avg_quality']:.0%}")
            print(f"   Total de páginas: {stats['total_pages']:,}")
            print(f"   Páginas processadas: {stats['processed_pages']:,}")
            if stats['total_pages'] > 0:
                proc_pct = (stats['processed_pages'] / stats['total_pages']) * 100
                print(f"   Taxa de processamento: {proc_pct:.1f}%")
        
        print("\n" + "="*80)

# ============================================================================
# SINGLETON GLOBAL
# ============================================================================

_curator_instance = None

def get_document_curator() -> DocumentCurator:
    """Retorna instância singleton do curador"""
    global _curator_instance
    
    if _curator_instance is None:
        _curator_instance = DocumentCurator()
    
    return _curator_instance

# ============================================================================
# CLI INTERATIVO
# ============================================================================

def interactive_curation():
    """Interface CLI interativa para curadoria"""
    curator = get_document_curator()
    
    print("\n" + "="*80)
    print("📚 SISTEMA DE CURADORIA DE DOCUMENTOS - MODO INTERATIVO")
    print("="*80)
    
    while True:
        print("\n📋 MENU:")
        print("1. Curar documento (automático)")
        print("2. Curar lote (todos os PDFs)")
        print("3. Ver documentos aprovados")
        print("4. Ver estatísticas")
        print("5. Remover aprovação")
        print("6. Sair")
        
        choice = input("\nEscolha uma opção: ").strip()
        
        if choice == '1':
            filename = input("Nome do arquivo PDF: ").strip()
            curator.curate_with_auto_metadata(filename)
        
        elif choice == '2':
            override = input("Reprocessar documentos já curados? (s/N): ").lower() == 's'
            results = curator.auto_curate_batch(override=override)
            print(f"\n✅ Processados: {results['success']}")
            print(f"❌ Falhas: {results['failed']}")
            print(f"⏭️  Ignorados: {results['skipped']}")
        
        elif choice == '3':
            approved = curator.get_approved_files()
            print(f"\n📚 Documentos aprovados ({len(approved)}):")
            for i, filename in enumerate(approved, 1):
                metadata = curator.get_metadata(filename)
                print(f"{i:3d}. {filename}")
                print(f"     Título: {metadata.get('title', 'N/A')}")
                print(f"     Autor: {metadata.get('author', 'N/A')}")
                print(f"     Nível: {metadata.get('evidence_level', 'N/A')}")
        
        elif choice == '4':
            curator.print_stats()
        
        elif choice == '5':
            filename = input("Nome do arquivo para remover: ").strip()
            if curator.remove_approval(filename):
                print("✅ Aprovação removida")
            else:
                print("❌ Documento não encontrado")
        
        elif choice == '6':
            print("\n👋 Até logo!")
            break
        
        else:
            print("❌ Opção inválida")

# ============================================================================
# TESTE
# ============================================================================

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        if sys.argv[1] == '--interactive' or sys.argv[1] == '-i':
            interactive_curation()
        elif sys.argv[1] == '--batch' or sys.argv[1] == '-b':
            curator = get_document_curator()
            override = '--override' in sys.argv
            results = curator.auto_curate_batch(override=override)
            curator.print_stats()
        elif sys.argv[1] == '--stats' or sys.argv[1] == '-s':
            curator = get_document_curator()
            curator.print_stats()
        else:
            # Curar arquivo específico
            curator = get_document_curator()
            curator.curate_with_auto_metadata(sys.argv[1])
    else:
        print("\nUso:")
        print("  python document_curator.py <arquivo.pdf>        # Curar arquivo específico")
        print("  python document_curator.py --batch              # Curar todos os PDFs")
        print("  python document_curator.py --batch --override   # Reprocessar todos")
        print("  python document_curator.py --stats              # Ver estatísticas")
        print("  python document_curator.py --interactive        # Modo interativo")
