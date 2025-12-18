# metadata_extractor.py
"""
Sistema Avançado de Extração de Metadados de PDFs
Versão TCC: 1.0 - Análise Inteligente das Primeiras Páginas
"""

import re
import logging
from pathlib import Path
from typing import Dict, Optional, List
import PyPDF2
from datetime import datetime

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class MetadataExtractor:
    """
    Extrator inteligente de metadados de documentos científicos
    
    Estratégia:
    1. Extrai metadados do PDF (se disponíveis)
    2. Analisa as primeiras 5 páginas
    3. Usa regex para identificar padrões
    4. Valida e normaliza informações
    """
    
    # Padrões para detecção de metadados
    PATTERNS = {
        'autor': [
            r'(?:Autor(?:es)?|Author(?:s)?)\s*[:\-]\s*(.+?)(?:\n|\.)',
            r'(?:Por|By)\s*[:\-]\s*(.+?)(?:\n|\.)',
            r'^([A-Z][a-z]+(?:\s+[A-Z][a-z]+){1,3})\s*(?:\n|,)',
            r'(?:Organizador(?:es)?)\s*[:\-]\s*(.+?)(?:\n|\.)',
        ],
        'titulo': [
            r'^([A-Z][A-Za-z\s]{10,100})$',
            r'(?:Título|Title)\s*[:\-]\s*(.+?)(?:\n)',
        ],
        'ano': [
            r'(?:19|20)\d{2}',
            r'(?:Copyright|©)\s*(\d{4})',
            r'(?:Edição|Edition)\s*(\d{4})',
        ],
        'editora': [
            r'(?:Editora|Publisher)\s*[:\-]\s*(.+?)(?:\n|\.)',
            r'(?:©|Copyright)\s*(?:\d{4}\s+)?(.+?)(?:\n|\.)',
        ],
        'edicao': [
            r'(\d+)[ªº°]?\s*(?:ed(?:ição|ition)?|Ed)',
        ],
        'isbn': [
            r'ISBN[:\-\s]*([\d\-]{10,17})',
        ],
        'doi': [
            r'DOI[:\-\s]*(10\.\d{4,}/[^\s]+)',
        ]
    }
    
    def __init__(self):
        """Inicializa extrator"""
        logger.info("📋 MetadataExtractor inicializado")
    
    def extract_from_pdf(self, pdf_path: str) -> Dict:
        """
        Extrai metadados completos de um PDF
        
        Args:
            pdf_path: Caminho do PDF
        
        Returns:
            Dict com metadados extraídos
        """
        pdf_path = Path(pdf_path)
        
        if not pdf_path.exists():
            logger.error(f"❌ PDF não encontrado: {pdf_path}")
            return {}
        
        logger.info(f"🔍 Extraindo metadados de: {pdf_path.name}")
        
        # 1. Tentar metadados nativos do PDF
        pdf_metadata = self._extract_pdf_metadata(pdf_path)
        
        # 2. Analisar primeiras páginas
        text_metadata = self._extract_from_text(pdf_path)
        
        # 3. Combinar e validar
        final_metadata = self._merge_metadata(pdf_metadata, text_metadata)
        
        # 4. Adicionar metadados do arquivo
        final_metadata.update({
            'filename': pdf_path.name,
            'file_size_mb': pdf_path.stat().st_size / (1024 * 1024),
            'extraction_date': datetime.now().isoformat(),
        })
        
        # Log resultado
        logger.info(f"✓ Metadados extraídos:")
        for key, value in final_metadata.items():
            if value:
                logger.info(f"   {key}: {value}")
        
        return final_metadata
    
    def _extract_pdf_metadata(self, pdf_path: Path) -> Dict:
        """Extrai metadados nativos do PDF"""
        metadata = {}
        
        try:
            with open(pdf_path, 'rb') as file:
                reader = PyPDF2.PdfReader(file)
                
                if reader.metadata:
                    # Mapear campos comuns
                    pdf_meta = reader.metadata
                    
                    metadata['author'] = self._clean_text(pdf_meta.get('/Author', ''))
                    metadata['title'] = self._clean_text(pdf_meta.get('/Title', ''))
                    metadata['subject'] = self._clean_text(pdf_meta.get('/Subject', ''))
                    metadata['creator'] = self._clean_text(pdf_meta.get('/Creator', ''))
                    metadata['producer'] = self._clean_text(pdf_meta.get('/Producer', ''))
                    
                    # Tentar extrair ano da data de criação
                    creation_date = pdf_meta.get('/CreationDate', '')
                    if creation_date:
                        year_match = re.search(r'(\d{4})', str(creation_date))
                        if year_match:
                            metadata['year'] = year_match.group(1)
                
                # Informações do documento
                metadata['num_pages'] = len(reader.pages)
                
                logger.info(f"✓ Metadados nativos extraídos: {len([v for v in metadata.values() if v])} campos")
        
        except Exception as e:
            logger.warning(f"⚠️ Erro ao extrair metadados nativos: {e}")
        
        return metadata
    
    def _extract_from_text(self, pdf_path: Path, max_pages: int = 5) -> Dict:
        """
        Analisa texto das primeiras páginas para extrair metadados
        
        Args:
            pdf_path: Caminho do PDF
            max_pages: Número máximo de páginas a analisar
        
        Returns:
            Dict com metadados extraídos do texto
        """
        metadata = {}
        
        try:
            with open(pdf_path, 'rb') as file:
                reader = PyPDF2.PdfReader(file)
                
                # Extrair texto das primeiras páginas
                first_pages_text = ""
                num_pages = min(max_pages, len(reader.pages))
                
                for i in range(num_pages):
                    try:
                        page_text = reader.pages[i].extract_text()
                        first_pages_text += page_text + "\n"
                    except Exception as e:
                        logger.warning(f"⚠️ Erro na página {i}: {e}")
                        continue
                
                if not first_pages_text.strip():
                    logger.warning("⚠️ Nenhum texto extraído das primeiras páginas")
                    return metadata
                
                # Aplicar regex patterns
                for field, patterns in self.PATTERNS.items():
                    for pattern in patterns:
                        matches = re.findall(pattern, first_pages_text, re.MULTILINE | re.IGNORECASE)
                        
                        if matches:
                            # Pegar primeira ocorrência válida
                            value = self._clean_text(matches[0])
                            
                            if value and len(value) > 2:
                                metadata[field] = value
                                break  # Primeira ocorrência válida
                
                # Heurísticas específicas
                metadata.update(self._apply_heuristics(first_pages_text))
                
                logger.info(f"✓ Metadados do texto extraídos: {len([v for v in metadata.values() if v])} campos")
        
        except Exception as e:
            logger.error(f"❌ Erro ao extrair texto: {e}")
        
        return metadata
    
    def _apply_heuristics(self, text: str) -> Dict:
        """
        Aplica heurísticas específicas para extração de metadados
        
        Args:
            text: Texto das primeiras páginas
        
        Returns:
            Dict com metadados adicionais
        """
        metadata = {}
        
        # Detectar tipo de documento
        text_lower = text.lower()
        
        if any(word in text_lower for word in ['artigo', 'article', 'paper', 'journal']):
            metadata['document_type'] = 'article'
        elif any(word in text_lower for word in ['livro', 'book', 'manual', 'handbook']):
            metadata['document_type'] = 'book'
        elif any(word in text_lower for word in ['tese', 'thesis', 'dissertação', 'dissertation']):
            metadata['document_type'] = 'thesis'
        elif any(word in text_lower for word in ['guia', 'guide', 'guideline', 'diretriz']):
            metadata['document_type'] = 'guideline'
        else:
            metadata['document_type'] = 'unknown'
        
        # Detectar idioma (simplificado)
        portuguese_words = ['nutrição', 'saúde', 'alimentação', 'brasileira', 'ministério']
        english_words = ['nutrition', 'health', 'diet', 'food', 'guidelines']
        
        pt_count = sum(1 for word in portuguese_words if word in text_lower)
        en_count = sum(1 for word in english_words if word in text_lower)
        
        if pt_count > en_count:
            metadata['language'] = 'pt'
        elif en_count > pt_count:
            metadata['language'] = 'en'
        else:
            metadata['language'] = 'unknown'
        
        return metadata
    
    def _merge_metadata(self, pdf_meta: Dict, text_meta: Dict) -> Dict:
        """
        Combina metadados de diferentes fontes
        
        Prioridade: Texto > PDF nativo (texto é mais confiável)
        
        Args:
            pdf_meta: Metadados do PDF
            text_meta: Metadados do texto
        
        Returns:
            Dict com metadados combinados
        """
        # Começar com metadados do PDF
        merged = {k: v for k, v in pdf_meta.items() if v}
        
        # Sobrescrever com metadados do texto (mais confiáveis)
        for key, value in text_meta.items():
            if value and (key not in merged or not merged[key]):
                merged[key] = value
        
        # Normalizar campos
        if 'author' in merged and 'autor' in merged:
            # Priorizar o mais completo
            if len(str(merged['autor'])) > len(str(merged['author'])):
                merged['author'] = merged['autor']
            del merged['autor']
        
        if 'title' in merged and 'titulo' in merged:
            if len(str(merged['titulo'])) > len(str(merged['title'])):
                merged['title'] = merged['titulo']
            del merged['titulo']
        
        # Validar campos
        merged = self._validate_metadata(merged)
        
        return merged
    
    def _validate_metadata(self, metadata: Dict) -> Dict:
        """Valida e limpa metadados"""
        validated = {}
        
        for key, value in metadata.items():
            if not value:
                continue
            
            # Validações específicas
            if key == 'year':
                try:
                    year = int(re.search(r'\d{4}', str(value)).group())
                    if 1900 <= year <= datetime.now().year:
                        validated[key] = str(year)
                except:
                    pass
            
            elif key in ['author', 'titulo', 'title']:
                # Remover caracteres especiais excessivos
                clean_value = re.sub(r'[^\w\s\-,.]', '', str(value))
                if 3 <= len(clean_value) <= 500:
                    validated[key] = clean_value
            
            elif key == 'isbn':
                # Validar ISBN
                isbn = re.sub(r'[^\d]', '', str(value))
                if len(isbn) in [10, 13]:
                    validated[key] = isbn
            
            else:
                validated[key] = value
        
        return validated
    
    def _clean_text(self, text: str) -> str:
        """Limpa texto extraído"""
        if not text:
            return ""
        
        # Converter para string
        text = str(text)
        
        # Remover quebras de linha excessivas
        text = re.sub(r'\n+', ' ', text)
        
        # Remover espaços múltiplos
        text = re.sub(r'\s+', ' ', text)
        
        # Remover caracteres de controle
        text = re.sub(r'[\x00-\x1f\x7f-\x9f]', '', text)
        
        # Trim
        text = text.strip()
        
        return text
    
    def extract_batch(self, pdf_paths: List[str]) -> Dict[str, Dict]:
        """
        Extrai metadados de múltiplos PDFs
        
        Args:
            pdf_paths: Lista de caminhos de PDFs
        
        Returns:
            Dict mapeando filename -> metadados
        """
        results = {}
        
        for pdf_path in pdf_paths:
            try:
                metadata = self.extract_from_pdf(pdf_path)
                filename = Path(pdf_path).name
                results[filename] = metadata
            except Exception as e:
                logger.error(f"❌ Erro ao processar {pdf_path}: {e}")
                results[Path(pdf_path).name] = {}
        
        logger.info(f"✓ Metadados extraídos de {len(results)} documentos")
        
        return results

# ============================================================================
# FUNÇÕES AUXILIARES
# ============================================================================

def extract_metadata_cli(pdf_path: str) -> Dict:
    """Função CLI para extração de metadados"""
    extractor = MetadataExtractor()
    return extractor.extract_from_pdf(pdf_path)

# ============================================================================
# TESTE
# ============================================================================

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 2:
        print("Uso: python metadata_extractor.py <caminho_do_pdf>")
        sys.exit(1)
    
    pdf_path = sys.argv[1]
    
    print("=" * 80)
    print("🔍 EXTRAÇÃO DE METADADOS")
    print("=" * 80)
    
    metadata = extract_metadata_cli(pdf_path)
    
    print("\n📋 Metadados Extraídos:")
    print("-" * 80)
    
    for key, value in metadata.items():
        if value:
            print(f"{key:20s}: {value}")
    
    print("\n✅ Extração concluída!")
