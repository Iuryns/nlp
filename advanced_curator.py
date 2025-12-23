# advanced_curator.py
"""
Curadoria Avançada com Análise de IA
Versão TCC: 2.0 - CORRIGIDO - Usa métodos corretos do DocumentCurator
"""

import logging
from pathlib import Path
from typing import Dict, List, Optional, Callable
import json

import google.generativeai as genai

import config
from document_curator import get_document_curator
from metadata_extractor import MetadataExtractor

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class AdvancedCurator:
    """
    Curadoria avançada usando IA para extrair e melhorar metadados
    """
    
    def __init__(self):
        """Inicializa curador avançado"""
        self.curator = get_document_curator()
        self.extractor = MetadataExtractor()
        
        # Configurar Gemini
        genai.configure(api_key=config.GEMINI_API_KEY)
        self.model = genai.GenerativeModel('gemini-2.0-flash-exp')
        
        logger.info("🤖 AdvancedCurator inicializado")
    
    def analyze_document_with_ai(self, pdf_path: str, extracted_metadata: Dict) -> Dict:
        """
        Usa IA para melhorar metadados extraídos
        
        Args:
            pdf_path: Caminho do PDF
            extracted_metadata: Metadados já extraídos
        
        Returns:
            Metadados melhorados pela IA
        """
        logger.info(f"🤖 Analisando {Path(pdf_path).name} com IA...")
        
        # Criar prompt para análise
        prompt = f"""
Analise os seguintes metadados extraídos de um documento científico sobre nutrição:

**Metadados Extraídos:**
- Título: {extracted_metadata.get('title', 'Desconhecido')}
- Autor: {extracted_metadata.get('author', 'Desconhecido')}
- Ano: {extracted_metadata.get('year', 'Desconhecido')}
- Tipo: {extracted_metadata.get('document_type', 'unknown')}
- Idioma: {extracted_metadata.get('language', 'unknown')}

**Tarefas:**
1. Corrija/melhore o TÍTULO se estiver incompleto ou mal formatado
2. Corrija/melhore o AUTOR se estiver incompleto
3. Infira o NÍVEL DE EVIDÊNCIA (A, B, C ou D):
   - A: Guidelines oficiais, revisões sistemáticas
   - B: Livros acadêmicos, artigos peer-reviewed
   - C: Teses, dissertações
   - D: Outros documentos

4. Infira a ÁREA TEMÁTICA principal:
   - nutricao_esportiva
   - nutricao_clinica
   - educacao_alimentar_nutricional
   - nutricao_geral

5. Avalie a RELEVÂNCIA para nutrição (0-10)

6. Adicione NOTAS relevantes sobre o documento

**Responda APENAS no formato JSON:**
{{
  "title": "título corrigido",
  "author": "autor corrigido",
  "evidence_level": "A/B/C/D",
  "thematic_area": "área",
  "relevance_score": 8,
  "notes": "observações sobre o documento"
}}
"""
        
        try:
            response = self.model.generate_content(prompt)
            result_text = response.text.strip()
            
            # Extrair JSON
            import re
            json_match = re.search(r'\{.*\}', result_text, re.DOTALL)
            
            if json_match:
                ai_metadata = json.loads(json_match.group())
                logger.debug(f"✓ Metadados extraídos da IA: {len(ai_metadata)} campos")
                return ai_metadata
            else:
                logger.warning("⚠️ IA não retornou JSON válido")
                return {}
                
        except Exception as e:
            logger.error(f"❌ Erro na análise com IA: {e}")
            return {}
    
    def curate_document_with_ai(self, pdf_path: str) -> bool:
        """
        Cura um documento usando extração automática + IA
        
        Args:
            pdf_path: Caminho do PDF
        
        Returns:
            True se curadoria bem-sucedida
        """
        pdf_path = Path(pdf_path)
        
        if not pdf_path.exists():
            logger.error(f"❌ Arquivo não encontrado: {pdf_path}")
            return False
        
        try:
            # 1. Extrair metadados básicos
            logger.info(f"📋 Extraindo metadados básicos de {pdf_path.name}...")
            basic_metadata = self.extractor.extract_from_pdf(str(pdf_path))
            
            # 2. Aprimorar com IA
            logger.info("🤖 Aprimorando com IA...")
            ai_improvements = self.analyze_document_with_ai(str(pdf_path), basic_metadata)
            
            # 3. Mesclar metadados
            final_metadata = {**basic_metadata, **ai_improvements}
            
            # Normalizar campos obrigatórios
            final_metadata['filename'] = pdf_path.name
            final_metadata['title'] = final_metadata.get('title', pdf_path.stem)
            final_metadata['author'] = final_metadata.get('author', 'Desconhecido')
            final_metadata['year'] = str(final_metadata.get('year', 'N/A'))
            final_metadata['evidence_level'] = final_metadata.get('evidence_level', 'D').upper()
            final_metadata['thematic_area'] = final_metadata.get('thematic_area', 'nutricao_geral')
            final_metadata['source_type'] = final_metadata.get('document_type', 'book')
            final_metadata['language'] = final_metadata.get('language', 'pt')
            
            # Campos opcionais
            final_metadata['relevance_score'] = final_metadata.get('relevance_score', 5)
            final_metadata['notes'] = final_metadata.get('notes', 'Curadoria automática com IA')
            final_metadata['curator'] = 'AdvancedCurator AI v2.0'
            final_metadata['approval_date'] = __import__('datetime').datetime.now().isoformat()
            
            # 4. Salvar no DocumentCurator (CORREÇÃO AQUI!)
            self.curator.approved_docs[pdf_path.name] = final_metadata
            self.curator.save_metadata()
            
            logger.info(f"✅ Metadados aprimorados por IA para {pdf_path.name}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Erro na curadoria com IA: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def curate_batch_with_ai(
        self,
        pdf_paths: List[str],
        progress_callback: Optional[Callable] = None
    ) -> Dict:
        """
        Cura múltiplos documentos em lote
        
        Args:
            pdf_paths: Lista de caminhos de PDFs
            progress_callback: Callback para progresso (current, total, filename)
        
        Returns:
            Dict com estatísticas
        """
        results = {
            'total': len(pdf_paths),
            'success': 0,
            'failed': 0,
            'errors': []
        }
        
        for i, pdf_path in enumerate(pdf_paths, 1):
            filename = Path(pdf_path).name
            
            if progress_callback:
                progress_callback(i, results['total'], filename)
            
            try:
                success = self.curate_document_with_ai(pdf_path)
                
                if success:
                    results['success'] += 1
                else:
                    results['failed'] += 1
                    results['errors'].append(f"Falha ao curar: {filename}")
                    
            except Exception as e:
                results['failed'] += 1
                results['errors'].append(f"{filename}: {str(e)}")
                logger.error(f"❌ Erro ao processar {filename}: {e}")
        
        logger.info(f"✅ Curadoria em lote concluída: {results['success']} sucesso, {results['failed']} falhas")
        
        return results


# ============================================================================
# SINGLETON
# ============================================================================

_advanced_curator_instance = None

def get_advanced_curator() -> AdvancedCurator:
    """Retorna instância singleton do curador avançado"""
    global _advanced_curator_instance
    
    if _advanced_curator_instance is None:
        _advanced_curator_instance = AdvancedCurator()
    
    return _advanced_curator_instance


# ============================================================================
# CLI
# ============================================================================

if __name__ == "__main__":
    import sys
    
    curator = get_advanced_curator()
    
    if len(sys.argv) > 1:
        if sys.argv[1] == "--batch":
            # Curar todos os PDFs
            from pathlib import Path
            doc_path = Path(config.DOCUMENTS_PATH)
            pdf_files = [str(f) for f in doc_path.glob("*.pdf")]
            
            results = curator.curate_batch_with_ai(pdf_files)
            
            print("\n" + "=" * 80)
            print("CURADORIA EM LOTE CONCLUÍDA")
            print("=" * 80)
            print(f"Total: {results['total']}")
            print(f"Sucesso: {results['success']}")
            print(f"Falhas: {results['failed']}")
            
            if results['errors']:
                print("\nErros:")
                for error in results['errors']:
                    print(f"  - {error}")
        else:
            # Curar arquivo específico
            curator.curate_document_with_ai(sys.argv[1])
    else:
        print("Uso:")
        print("  python advanced_curator.py arquivo.pdf   # Curar um")
        print("  python advanced_curator.py --batch        # Curar todos")
