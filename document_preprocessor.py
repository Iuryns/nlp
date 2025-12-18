# document_preprocessor.py
"""
Pré-processador Avançado de Documentos
Versão TCC: 1.0 - Detecção de Páginas Não Relevantes
"""

import re
import logging
from typing import List, Dict, Tuple
from pathlib import Path
import PyPDF2
from langchain_core.documents import Document

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DocumentPreprocessor:
    """
    Pré-processador inteligente de documentos científicos
    
    Funcionalidades:
    1. Detecta páginas não relevantes (capas, índices, etc.)
    2. Remove headers e footers
    3. Limpa ruído do texto
    4. Identifica seções importantes
    5. Valida qualidade do conteúdo
    """
    
    # Padrões para detecção de páginas não relevantes
    NON_RELEVANT_PATTERNS = [
        # Capas e folhas de rosto
        r'(?i)^(?:capa|cover|title page)',
        r'(?i)direitos? reservados?',
        r'(?i)copyright\s+©',
        r'(?i)(?:todos os )?direitos? (?:são )?reservados?',
        
        # Índices e sumários
        r'(?i)^(?:sumário|índice|table of contents|contents)',
        r'(?i)^(?:lista de )?(?:figuras?|tabelas?|gráficos?)',
        
        # Páginas administrativas
        r'(?i)^(?:agradecimentos?|acknowledgments?)',
        r'(?i)^(?:prefácio|preface|foreword)',
        r'(?i)^(?:dedicatória|dedication)',
        r'(?i)^(?:sobre o autor|about the author)',
        
        # Referências bibliográficas (página inteira)
        r'(?i)^(?:referências?|bibliography|references)',
        r'(?i)^(?:bibliografia)',
        
        # Anexos e apêndices (início)
        r'(?i)^(?:anexos?|apêndices?|appendix|appendices)',
    ]
    
    # Padrões de headers/footers
    HEADER_FOOTER_PATTERNS = [
        r'^\d+\s*$',  # Apenas número de página
        r'^página\s+\d+',  # "Página X"
        r'^\d+\s+[A-Z][a-z]+',  # "12 Capítulo"
        r'^capítulo\s+\d+',  # "Capítulo 1"
    ]
    
    # Padrões de ruído
    NOISE_PATTERNS = [
        r'\[imagem:.*?\]',  # Marcadores de imagem
        r'\[figura\s+\d+.*?\]',  # Legendas de figura
        r'\[tabela\s+\d+.*?\]',  # Legendas de tabela
        r'https?://[^\s]+',  # URLs (opcionalmente manter)
    ]
    
    def __init__(
        self,
        min_text_length: int = 100,
        max_header_footer_length: int = 50,
        skip_first_pages: int = 3,
        skip_last_pages: int = 5
    ):
        """
        Inicializa pré-processador
        
        Args:
            min_text_length: Tamanho mínimo de texto válido por página
            max_header_footer_length: Tamanho máximo de header/footer
            skip_first_pages: Páginas iniciais a ignorar (padrão)
            skip_last_pages: Páginas finais a ignorar (padrão)
        """
        self.min_text_length = min_text_length
        self.max_header_footer_length = max_header_footer_length
        self.skip_first_pages = skip_first_pages
        self.skip_last_pages = skip_last_pages
        
        logger.info("🔧 DocumentPreprocessor inicializado")
    
    def process_pdf(self, pdf_path: str) -> Tuple[List[Document], Dict]:
        """
        Processa PDF completo
        
        Args:
            pdf_path: Caminho do PDF
        
        Returns:
            Tupla (documentos_processados, estatísticas)
        """
        pdf_path = Path(pdf_path)
        logger.info(f"📄 Processando: {pdf_path.name}")
        
        documents = []
        stats = {
            'total_pages': 0,
            'processed_pages': 0,
            'skipped_pages': 0,
            'non_relevant_pages': 0,
            'low_quality_pages': 0,
            'extracted_text_length': 0
        }
        
        try:
            with open(pdf_path, 'rb') as file:
                reader = PyPDF2.PdfReader(file)
                stats['total_pages'] = len(reader.pages)
                
                # Determinar páginas a processar
                start_page = self.skip_first_pages
                end_page = len(reader.pages) - self.skip_last_pages
                
                logger.info(f"📊 Analisando páginas {start_page} a {end_page} de {stats['total_pages']}")
                
                for page_num in range(start_page, end_page):
                    try:
                        page = reader.pages[page_num]
                        text = page.extract_text()
                        
                        # Avaliar página
                        is_relevant, reason = self._is_page_relevant(text, page_num)
                        
                        if not is_relevant:
                            logger.debug(f"⏭️  Página {page_num + 1} ignorada: {reason}")
                            stats['non_relevant_pages'] += 1
                            continue
                        
                        # Limpar texto
                        cleaned_text = self._clean_text(text)
                        
                        # Validar qualidade
                        if not self._is_quality_text(cleaned_text):
                            logger.debug(f"⚠️  Página {page_num + 1}: texto de baixa qualidade")
                            stats['low_quality_pages'] += 1
                            continue
                        
                        # Criar documento
                        doc = Document(
                            page_content=cleaned_text,
                            metadata={
                                'source': str(pdf_path),
                                'filename': pdf_path.name,
                                'page': page_num + 1,
                                'total_pages': stats['total_pages']
                            }
                        )
                        
                        documents.append(doc)
                        stats['processed_pages'] += 1
                        stats['extracted_text_length'] += len(cleaned_text)
                    
                    except Exception as e:
                        logger.warning(f"⚠️ Erro na página {page_num + 1}: {e}")
                        stats['skipped_pages'] += 1
                
                stats['skipped_pages'] += (self.skip_first_pages + self.skip_last_pages)
                
                # Log resumo
                logger.info(f"✓ Processamento concluído:")
                logger.info(f"   Total de páginas: {stats['total_pages']}")
                logger.info(f"   Páginas processadas: {stats['processed_pages']}")
                logger.info(f"   Páginas ignoradas: {stats['skipped_pages']}")
                logger.info(f"   Páginas não relevantes: {stats['non_relevant_pages']}")
                logger.info(f"   Texto extraído: {stats['extracted_text_length']:,} caracteres")
        
        except Exception as e:
            logger.error(f"❌ Erro ao processar PDF: {e}")
        
        return documents, stats
    
    def _is_page_relevant(self, text: str, page_num: int) -> Tuple[bool, str]:
        """
        Determina se uma página é relevante
        
        Args:
            text: Texto da página
            page_num: Número da página
        
        Returns:
            Tupla (é_relevante, motivo)
        """
        if not text or len(text.strip()) < self.min_text_length:
            return False, "Texto muito curto"
        
        text_lower = text.lower()
        
        # Verificar padrões de páginas não relevantes
        for pattern in self.NON_RELEVANT_PATTERNS:
            if re.search(pattern, text_lower):
                return False, f"Padrão detectado: {pattern[:30]}"
        
        # Verificar se é apenas imagem/gráfico
        text_words = text.split()
        if len(text_words) < 20:
            return False, "Pouco texto (possível imagem)"
        
        # Verificar densidade de texto
        avg_word_length = sum(len(w) for w in text_words) / len(text_words)
        if avg_word_length < 3:
            return False, "Densidade de texto baixa"
        
        return True, "Página relevante"
    
    def _clean_text(self, text: str) -> str:
        """
        Limpa texto de ruído
        
        Args:
            text: Texto bruto
        
        Returns:
            Texto limpo
        """
        # Remover headers e footers (linhas curtas no início/fim)
        lines = text.split('\n')
        
        # Filtrar linhas muito curtas
        filtered_lines = []
        for line in lines:
            line_clean = line.strip()
            
            # Ignorar headers/footers
            if len(line_clean) < self.max_header_footer_length:
                # Verificar se é header/footer
                is_header_footer = any(
                    re.match(pattern, line_clean)
                    for pattern in self.HEADER_FOOTER_PATTERNS
                )
                if is_header_footer:
                    continue
            
            filtered_lines.append(line_clean)
        
        text = '\n'.join(filtered_lines)
        
        # Remover padrões de ruído
        for pattern in self.NOISE_PATTERNS:
            text = re.sub(pattern, '', text)
        
        # Normalizar espaços em branco
        text = re.sub(r'\n{3,}', '\n\n', text)  # Máximo 2 quebras
        text = re.sub(r' {2,}', ' ', text)  # Máximo 1 espaço
        
        # Remover linhas vazias no início/fim
        text = text.strip()
        
        return text
    
    def _is_quality_text(self, text: str) -> bool:
        """
        Valida qualidade do texto
        
        Args:
            text: Texto a validar
        
        Returns:
            True se texto é de qualidade
        """
        if not text or len(text) < self.min_text_length:
            return False
        
        # Calcular proporção de caracteres alfabéticos
        alpha_chars = sum(c.isalpha() for c in text)
        total_chars = len(text)
        
        if total_chars == 0:
            return False
        
        alpha_ratio = alpha_chars / total_chars
        
        # Texto deve ter pelo menos 60% de caracteres alfabéticos
        if alpha_ratio < 0.6:
            return False
        
        # Verificar presença de palavras comuns
        text_lower = text.lower()
        common_words = ['a', 'o', 'de', 'e', 'para', 'com', 'em', 'the', 'of', 'and', 'to']
        word_count = sum(1 for word in common_words if f' {word} ' in text_lower)
        
        if word_count < 3:
            return False
        
        return True
    
    def batch_process(self, pdf_paths: List[str]) -> Tuple[List[Document], Dict]:
        """
        Processa múltiplos PDFs
        
        Args:
            pdf_paths: Lista de caminhos de PDFs
        
        Returns:
            Tupla (todos_documentos, estatísticas_agregadas)
        """
        all_documents = []
        aggregated_stats = {
            'total_files': len(pdf_paths),
            'successful_files': 0,
            'failed_files': 0,
            'total_pages': 0,
            'processed_pages': 0,
            'total_text_length': 0
        }
        
        for pdf_path in pdf_paths:
            try:
                documents, stats = self.process_pdf(pdf_path)
                
                all_documents.extend(documents)
                
                aggregated_stats['successful_files'] += 1
                aggregated_stats['total_pages'] += stats['total_pages']
                aggregated_stats['processed_pages'] += stats['processed_pages']
                aggregated_stats['total_text_length'] += stats['extracted_text_length']
            
            except Exception as e:
                logger.error(f"❌ Falha ao processar {pdf_path}: {e}")
                aggregated_stats['failed_files'] += 1
        
        logger.info(f"\n✓ Processamento em lote concluído:")
        logger.info(f"   Arquivos processados: {aggregated_stats['successful_files']}/{aggregated_stats['total_files']}")
        logger.info(f"   Total de páginas: {aggregated_stats['total_pages']}")
        logger.info(f"   Páginas válidas: {aggregated_stats['processed_pages']}")
        logger.info(f"   Documentos gerados: {len(all_documents)}")
        
        return all_documents, aggregated_stats

# ============================================================================
# TESTE
# ============================================================================

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 2:
        print("Uso: python document_preprocessor.py <caminho_do_pdf>")
        sys.exit(1)
    
    pdf_path = sys.argv[1]
    
    print("=" * 80)
    print("🔧 PRÉ-PROCESSAMENTO DE DOCUMENTO")
    print("=" * 80)
    
    preprocessor = DocumentPreprocessor()
    documents, stats = preprocessor.process_pdf(pdf_path)
    
    print(f"\n📊 Estatísticas:")
    print("-" * 80)
    for key, value in stats.items():
        print(f"{key:30s}: {value}")
    
    print(f"\n📄 Documentos gerados: {len(documents)}")
    
    if documents:
        print(f"\n✓ Exemplo do primeiro documento:")
        print("-" * 80)
        print(documents[0].page_content[:500] + "...")
    
    print("\n✅ Pré-processamento concluído!")
