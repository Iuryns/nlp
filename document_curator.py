# document_curator.py
"""
Sistema de Curadoria de Documentos Científicos
Garante qualidade e rastreabilidade do corpus
Versão TCC: 1.0
"""

import json
import os
import logging
from pathlib import Path
from typing import Dict, List, Optional
from datetime import datetime
from dataclasses import dataclass, asdict

logger = logging.getLogger(__name__)

@dataclass
class CuratedDocument:
    """Documento curado com metadados completos"""
    filename: str
    source_type: str  # diretriz_oficial, livro_tecnico, artigo_cientifico
    evidence_level: str  # A, B, C, D
    authority: str  # Instituição/autor
    title: str
    year: int
    area: str  # nutrição_geral, esportiva, clínica, etc
    approved_by: str  # Quem aprovou a inclusão
    approval_date: str
    description: str
    file_hash: Optional[str] = None
    tags: List[str] = None
    
    def __post_init__(self):
        if self.tags is None:
            self.tags = []

class DocumentCurator:
    """
    Gerenciador de curadoria de documentos
    
    Responsabilidades:
    1. Manter registro de documentos aprovados
    2. Validar novos documentos antes de indexação
    3. Gerar metadata estruturada para hierarquia de evidência
    """
    
    def __init__(self, curated_file: str = "./curated_sources.json"):
        self.curated_file = Path(curated_file)
        self.documents: Dict[str, CuratedDocument] = {}
        self.load_curated_list()
    
    def load_curated_list(self) -> None:
        """Carrega lista de documentos curados"""
        if not self.curated_file.exists():
            logger.warning(f"⚠️ Arquivo de curadoria não encontrado: {self.curated_file}")
            logger.info("📝 Criando novo arquivo de curadoria...")
            self.save_curated_list()
            return
        
        try:
            with open(self.curated_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            for filename, doc_data in data.items():
                self.documents[filename] = CuratedDocument(**doc_data)
            
            logger.info(f"✓ {len(self.documents)} documentos curados carregados")
        
        except Exception as e:
            logger.error(f"❌ Erro ao carregar curadoria: {e}")
            self.documents = {}
    
    def save_curated_list(self) -> None:
        """Salva lista de documentos curados"""
        try:
            data = {
                filename: asdict(doc)
                for filename, doc in self.documents.items()
            }
            
            with open(self.curated_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            
            logger.info(f"✓ Lista de curadoria salva: {self.curated_file}")
        
        except Exception as e:
            logger.error(f"❌ Erro ao salvar curadoria: {e}")
    
    def add_curated_document(self, document: CuratedDocument) -> bool:
        """
        Adiciona documento à lista curada
        
        Args:
            document: Documento curado
        
        Returns:
            True se adicionado com sucesso
        """
        if document.filename in self.documents:
            logger.warning(f"⚠️ Documento já existe: {document.filename}")
            return False
        
        # Validar campos obrigatórios
        import config
        if document.source_type not in config.ACCEPTED_SOURCE_TYPES:
            logger.error(f"❌ Tipo de fonte inválido: {document.source_type}")
            return False
        
        if document.evidence_level not in config.EVIDENCE_LEVELS:
            logger.error(f"❌ Nível de evidência inválido: {document.evidence_level}")
            return False
        
        self.documents[document.filename] = document
        self.save_curated_list()
        
        logger.info(f"✅ Documento curado adicionado: {document.filename}")
        logger.info(f"   Tipo: {document.source_type} | Evidência: {document.evidence_level}")
        
        return True
    
    def is_approved(self, filename: str) -> bool:
        """Verifica se documento está aprovado"""
        return filename in self.documents
    
    def get_metadata(self, filename: str) -> Optional[Dict]:
        """Retorna metadata completa de documento curado"""
        if filename not in self.documents:
            return None
        
        doc = self.documents[filename]
        import config
        evidence_info = config.EVIDENCE_LEVELS[doc.evidence_level]
        
        return {
            'filename': doc.filename,
            'source_type': doc.source_type,
            'evidence_level': doc.evidence_level,
            'evidence_score': evidence_info['score'],
            'authority': doc.authority,
            'title': doc.title,
            'year': doc.year,
            'area': doc.area,
            'approved_by': doc.approved_by,
            'approval_date': doc.approval_date,
            'description': doc.description,
            'tags': doc.tags
        }
    
    def get_approved_files(self) -> List[str]:
        """Retorna lista de arquivos aprovados"""
        return list(self.documents.keys())
    
    def generate_corpus_summary(self) -> str:
        """Gera resumo do corpus para abstenção"""
        if not self.documents:
            return "Nenhum documento disponível"
        
        # Agrupar por área
        by_area = {}
        for doc in self.documents.values():
            if doc.area not in by_area:
                by_area[doc.area] = []
            by_area[doc.area].append(doc.title)
        
        summary = ""
        for area, titles in by_area.items():
            summary += f"\n**{area.replace('_', ' ').title()}:**\n"
            for title in titles[:3]:  # Primeiros 3
                summary += f"  • {title}\n"
        
        return summary
    
    def create_sample_curation(self) -> None:
        """Cria exemplo de curadoria para começar"""
        samples = [
            CuratedDocument(
                filename="guia_alimentar_2014.pdf",
                source_type="diretriz_oficial",
                evidence_level="A",
                authority="Ministério da Saúde",
                title="Guia Alimentar para a População Brasileira",
                year=2014,
                area="nutrição_geral",
                approved_by="Coord. TCC",
                approval_date=datetime.now().strftime("%Y-%m-%d"),
                description="Diretriz oficial do Ministério da Saúde sobre alimentação saudável",
                tags=["alimentação saudável", "GAPB", "diretriz"]
            ),
            CuratedDocument(
                filename="krause_alimentos_nutricao.pdf",
                source_type="livro_tecnico",
                evidence_level="B",
                authority="Mahan, L.K. & Raymond, J.L.",
                title="Krause: Alimentos, Nutrição e Dietoterapia",
                year=2018,
                area="nutrição_clínica",
                approved_by="Coord. TCC",
                approval_date=datetime.now().strftime("%Y-%m-%d"),
                description="Livro-texto referência em nutrição clínica",
                tags=["nutrição clínica", "dietoterapia", "krause"]
            )
        ]
        
        for doc in samples:
            self.add_curated_document(doc)
        
        logger.info("✅ Curadoria de exemplo criada")

# Instância global
_curator = None

def get_document_curator() -> DocumentCurator:
    """Retorna instância singleton do curador"""
    global _curator
    if _curator is None:
        import config
        _curator = DocumentCurator(config.CURATED_SOURCES_PATH)
    return _curator
