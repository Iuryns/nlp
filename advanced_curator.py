# advanced_curator.py
"""
Curadoria Avançada com Análise de IA
Versão TCC: 1.0 - Melhora Automática de Metadados
"""

import logging
from pathlib import Path
from typing import Dict, List
import google.generativeai as genai

import config
from document_curator import get_document_curator
from metadata_extractor import MetadataExtractor

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class AdvancedCurator:
    """
    Curadoria avançada usando IA para melhorar metadados
    """
    
    def __init__(self):
        """Inicializa curador avançado"""
        self.curator = get_document_curator()
        self.extractor = MetadataExtractor()
        
        # Configurar Gemini
        genai.configure(api_key=config.GEMINI_API_KEY)
        self.model = genai.GenerativeModel('gemini-2.5-flash')
        
        logger.info("🤖 AdvancedCurator inicializado")
    
    def analyze_document_with_ai(self, pdf_path: str, extracted_metadata: Dict) -> Dict:
        """
        Usa IA para melhorar metadados extraídos
        
        Args:
            pdf_path: Caminho do PDF
            extracted_metadata: Metadados já extraídos
        
        Returns:
            Metadados melhorados
        """
        # Criar prompt para análise
        prompt = f"""
Analise os seguintes metadados extraídos de um documento científico sobre nutrição:

Título: {extracted_metadata.get('title', 'Desconhecido')}
Autor: {extracted_metadata.get('author', 'Desconhecido')}
Ano: {extracted_metadata.get('year', 'Desconhecido')}
Tipo: {extracted_metadata.get('document_type', 'unknown')}
Idioma: {extracted_metadata.get('language', 'unknown')}

Tarefas:
1. Corrija/melhore o TÍTULO se estiver incompleto ou mal formatado
2. Corrija/melhore o AUTOR se estiver incompleto
3. Infira o NÍVEL DE EVIDÊNCIA (A, B, C ou D):
   - A: Guidelines oficiais, revisões sistemáticas
   - B: Livros acadêmicos, artigos peer-reviewed
   - C: Teses, dissertações
   - D: Outros documentos

4. Infira a ÁREA TEMÁTICA principal:
   - nutrição_esportiva
   - nutrição_clínica
   - educação_alimentar_nutricional
   - nutrição_geral

5. Avalie a RELEVÂNCIA para nutrição (0-10)

Responda APENAS no formato JSON:
{{
  "title": "título corrigido",
  "author": "autor corrigido",
  "evidence_level": "A/B/C/D",
  "area": "área",
  "relevance_score": 8,
  "notes": "observações sobre o documento"
}}
"""
        
        try:
            response = self.model.generate_content(prompt)
            result_text = response.text.strip()
            
            # Extrair JSON
            import json
            import re
            
            # Tentar extrair JSON do texto
            json_match = re.search(r'\{.*\}', result_text, re.DOTALL)
            if json_match:
                ai_metadata = json.loads(json_match.group())
                
                logger.info("✓ Metadados melhorados com IA")
                return ai_metadata
            
            logger.warning("⚠️ IA não retornou JSON válido")
            return {}
        
        except Exception as e:
            logger.error(f"❌ Erro na análise com IA: {e}")
            return {}
    
    def improve_curation(self, filename: str) -> bool:
        """
        Melhora curadoria existente com IA
        
        Args:
            filename: Nome do arquivo PDF
        
        Returns:
            True se melhorado com sucesso
        """
        pdf_path = Path(config.DOCUMENTS_PATH) / filename
        
        if not pdf_path.exists():
            logger.error(f"❌ Arquivo não encontrado: {filename}")
            return False
        
        # Verificar se já está curado
        if not self.curator.is_approved(filename):
            logger.error(f"❌ Documento não está curado: {filename}")
            return False
        
        logger.info(f"🔍 Melhorando curadoria: {filename}")
        
        # Extrair metadados atuais
        current_metadata = self.curator.get_metadata(filename)
        
        # Analisar com IA
        ai_improvements = self.analyze_document_with_ai(str(pdf_path), current_metadata)
        
        if not ai_improvements:
            logger.warning("⚠️ Nenhuma melhoria da IA")
            return False
        
        # Atualizar metadados
        updated_metadata = {**current_metadata, **ai_improvements}
        updated_metadata['curator'] = 'AI-Enhanced v1.0'
        updated_metadata['ai_enhanced'] = True
        
        # Salvar
        self.curator.approved_docs[filename] = updated_metadata
        self.curator.save_metadata()
        
        logger.info(f"✅ Curadoria melhorada:")
        logger.info(f"   Nível: {ai_improvements.get('evidence_level', 'N/A')}")
        logger.info(f"   Área: {ai_improvements.get('area', 'N/A')}")
        logger.info(f"   Relevância: {ai_improvements.get('relevance_score', 'N/A')}/10")
        
        return True
    
    def improve_all(self) -> Dict:
        """
        Melhora curadoria de todos os documentos
        
        Returns:
            Estatísticas
        """
        approved = self.curator.get_approved_files()
        
        results = {
            'total': len(approved),
            'improved': 0,
            'failed': 0,
            'skipped': 0
        }
        
        for i, filename in enumerate(approved, 1):
            logger.info(f"\n[{i}/{results['total']}] Processando: {filename}")
            
            # Verificar se já foi melhorado
            metadata = self.curator.get_metadata(filename)
            if metadata.get('ai_enhanced'):
                logger.info("⏭️ Já foi melhorado com IA")
                results['skipped'] += 1
                continue
            
            if self.improve_curation(filename):
                results['improved'] += 1
            else:
                results['failed'] += 1
        
        logger.info(f"\n✓ Melhorias concluídas:")
        logger.info(f"   Total: {results['total']}")
        logger.info(f"   Melhorados: {results['improved']}")
        logger.info(f"   Falhas: {results['failed']}")
        logger.info(f"   Ignorados: {results['skipped']}")
        
        return results

# ============================================================================
# CLI
# ============================================================================

if __name__ == "__main__":
    import sys
    
    curator = AdvancedCurator()
    
    if len(sys.argv) > 1:
        if sys.argv[1] == '--all':
            curator.improve_all()
        else:
            curator.improve_curation(sys.argv[1])
    else:
        print("Uso:")
        print("  python advanced_curator.py <arquivo.pdf>  # Melhorar um")
        print("  python advanced_curator.py --all          # Melhorar todos")
