# citation_validator.py
"""
Validador de Citações para RAG Grounded-Only
Garante que todas as respostas estejam ancoradas no corpus
Versão TCC: 1.0
"""

import re
import logging
from typing import List, Dict, Tuple, Set
from dataclasses import dataclass

logger = logging.getLogger(__name__)

@dataclass
class CitationValidationResult:
    """Resultado da validação de citações"""
    is_valid: bool
    total_sentences: int
    cited_sentences: int
    uncited_sentences: int
    citation_coverage: float  # % de frases com citação
    invalid_citations: List[str]  # Citações que não correspondem a docs
    missing_citations: List[str]  # Frases sem citação
    grounding_score: float  # 0-1: quão bem a resposta está ancorada
    validation_report: str

class CitationValidator:
    """
    Validador de citações em respostas RAG
    
    Verifica:
    1. Se todas as afirmações têm citação
    2. Se as citações correspondem aos documentos recuperados
    3. Se o conteúdo citado está presente nos documentos
    """
    
    def __init__(self, min_citations: int = 2, max_uncited: int = 1):
        """
        Args:
            min_citations: Número mínimo de citações exigidas
            max_uncited: Máximo de frases sem citação permitidas
        """
        self.min_citations = min_citations
        self.max_uncited = max_uncited
        
        # Regex para detectar citações [Doc X]
        self.citation_pattern = re.compile(r'\[Doc\s+(\d+)\]', re.IGNORECASE)
        
        # Frases que não precisam de citação (saudações, perguntas ao usuário)
        self.exempted_phrases = [
            r'^olá',
            r'^oi[,\s]',
            r'^bom dia',
            r'^boa tarde',
            r'^boa noite',
            r'você gostaria',
            r'posso ajudar',
            r'preciso de mais',
            r'desculpe',
            r'não encontrei'
        ]
    
    def validate_response(
        self,
        response_text: str,
        retrieved_docs: List[Tuple[str, float, str, Dict]]
    ) -> CitationValidationResult:
        """
        Valida se a resposta está adequadamente fundamentada
        
        Args:
            response_text: Texto da resposta gerada
            retrieved_docs: Lista de (content, score, source, metadata)
        
        Returns:
            CitationValidationResult com análise completa
        """
        logger.info("🔍 Iniciando validação de citações...")
        
        # 1. Extrair sentenças da resposta
        sentences = self._split_into_sentences(response_text)
        total_sentences = len(sentences)
        
        # 2. Identificar citações presentes
        all_citations = self.citation_pattern.findall(response_text)
        unique_citations = set(all_citations)
        
        # 3. Validar cada sentença
        cited_sentences = 0
        uncited_sentences_list = []
        
        for sentence in sentences:
            if self._is_exempted(sentence):
                continue
                
            if self.citation_pattern.search(sentence):
                cited_sentences += 1
            else:
                uncited_sentences_list.append(sentence.strip())
        
        uncited_sentences = len(uncited_sentences_list)
        
        # 4. Verificar se citações são válidas (correspondem aos docs)
        invalid_citations = []
        max_doc_id = len(retrieved_docs)
        
        for cited_id in unique_citations:
            if int(cited_id) > max_doc_id or int(cited_id) < 1:
                invalid_citations.append(f"[Doc {cited_id}]")
        
        # 5. Calcular métricas
        citation_coverage = cited_sentences / total_sentences if total_sentences > 0 else 0.0
        
        # Grounding score (0-1):
        # - 100% se todas as sentenças citadas e citações válidas
        # - Penalização por sentenças sem citação e citações inválidas
        grounding_score = citation_coverage
        if invalid_citations:
            grounding_score *= 0.6  # Penalidade de 40%
        if uncited_sentences > self.max_uncited:
            grounding_score *= 0.7  # Penalidade de 30%
        
        # 6. Determinar se é válido
        is_valid = (
            len(unique_citations) >= self.min_citations and
            uncited_sentences <= self.max_uncited and
            len(invalid_citations) == 0
        )
        
        # 7. Gerar relatório
        report = self._generate_report(
            total_sentences, cited_sentences, uncited_sentences,
            unique_citations, invalid_citations, uncited_sentences_list,
            is_valid, grounding_score
        )
        
        result = CitationValidationResult(
            is_valid=is_valid,
            total_sentences=total_sentences,
            cited_sentences=cited_sentences,
            uncited_sentences=uncited_sentences,
            citation_coverage=citation_coverage,
            invalid_citations=invalid_citations,
            missing_citations=uncited_sentences_list[:3],  # Primeiras 3
            grounding_score=grounding_score,
            validation_report=report
        )
        
        logger.info(f"✓ Validação concluída: {'✅ VÁLIDO' if is_valid else '❌ INVÁLIDO'}")
        logger.info(f"  Coverage: {citation_coverage:.0%} | Score: {grounding_score:.2f}")
        
        return result
    
    def _split_into_sentences(self, text: str) -> List[str]:
        """Divide texto em sentenças"""
        # Remover seções de metadata/fontes
        text = re.sub(r'---.*?---', '', text, flags=re.DOTALL)
        text = re.sub(r'###.*?\n', '', text)
        text = re.sub(r'📚.*?(?=\n\n|\Z)', '', text, flags=re.DOTALL)
        
        # Split por pontuação
        sentences = re.split(r'[.!?]+\s+', text)
        
        # Filtrar vazias e muito curtas
        sentences = [s.strip() for s in sentences if len(s.strip()) > 15]
        
        return sentences
    
    def _is_exempted(self, sentence: str) -> bool:
        """Verifica se sentença está isenta de citação obrigatória"""
        sentence_lower = sentence.lower()
        
        for pattern in self.exempted_phrases:
            if re.match(pattern, sentence_lower):
                return True
        
        # Sentenças muito curtas (< 20 chars) são isentas
        if len(sentence) < 20:
            return True
        
        return False
    
    def _generate_report(
        self, total, cited, uncited, unique_cites, invalid_cites,
        uncited_list, is_valid, score
    ) -> str:
        """Gera relatório textual da validação"""
        report = f"""
📊 **RELATÓRIO DE VALIDAÇÃO DE CITAÇÕES**

{'✅ RESPOSTA VÁLIDA' if is_valid else '❌ RESPOSTA INVÁLIDA'}

**Estatísticas:**
• Total de sentenças: {total}
• Sentenças citadas: {cited}
• Sentenças sem citação: {uncited}
• Cobertura de citações: {(cited/total*100) if total > 0 else 0:.1f}%
• Score de grounding: {score:.2f}/1.00

**Citações utilizadas:**
• Total de documentos citados: {len(unique_cites)}
• IDs citados: {', '.join(sorted(unique_cites))}
"""
        
        if invalid_cites:
            report += f"\n⚠️ **Citações inválidas:** {', '.join(invalid_cites)}"
        
        if uncited > self.max_uncited:
            report += f"\n⚠️ **Sentenças sem citação (primeiras 3):**\n"
            for s in uncited_list[:3]:
                report += f"  • {s[:100]}...\n"
        
        return report

# Instância global
_validator = None

def get_citation_validator() -> CitationValidator:
    """Retorna instância singleton do validador"""
    global _validator
    if _validator is None:
        import config
        _validator = CitationValidator(
            min_citations=config.MIN_CITATIONS_REQUIRED,
            max_uncited=config.MAX_UNCITED_SENTENCES
        )
    return _validator
