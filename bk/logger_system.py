# logger_system.py
"""
Sistema de Logging Avançado para Análise de Conversas
Registra todas as interações usuário-chatbot para análise posterior
"""
import json
import os
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional
import logging

logger = logging.getLogger(__name__)


class ConversationLogger:
    """
    Logger de conversas com análise de qualidade
    """
    
    def __init__(self, log_dir: str = "./logs"):
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(parents=True, exist_ok=True)
        
        # Arquivo de log principal (JSON Lines)
        self.main_log_file = self.log_dir / "conversations.jsonl"
        
        # Arquivo de métricas agregadas
        self.metrics_file = self.log_dir / "metrics.json"
        
        # Arquivo de log diário
        today = datetime.now().strftime("%Y-%m-%d")
        self.daily_log_file = self.log_dir / f"conversation_{today}.jsonl"
        
        logger.info(f"✓ ConversationLogger inicializado em: {self.log_dir}")
    
    def log_interaction(
        self,
        user_query: str,
        bot_response: str,
        metadata: Optional[Dict] = None
    ) -> str:
        """
        Registra uma interação completa
        
        Args:
            user_query: Pergunta do usuário
            bot_response: Resposta do chatbot
            metadata: Dados adicionais (fontes, confiança, etc)
        
        Returns:
            ID da interação
        """
        interaction_id = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        
        log_entry = {
            "interaction_id": interaction_id,
            "timestamp": datetime.now().isoformat(),
            "user_query": user_query,
            "bot_response": bot_response,
            "query_length": len(user_query),
            "response_length": len(bot_response),
            "metadata": metadata or {}
        }
        
        # Adicionar análise automática
        log_entry["analysis"] = self._analyze_interaction(user_query, bot_response, metadata)
        
        # Salvar em JSONL (append)
        try:
            with open(self.main_log_file, 'a', encoding='utf-8') as f:
                f.write(json.dumps(log_entry, ensure_ascii=False) + '\n')
            
            with open(self.daily_log_file, 'a', encoding='utf-8') as f:
                f.write(json.dumps(log_entry, ensure_ascii=False) + '\n')
            
            logger.debug(f"✓ Interação {interaction_id} registrada")
            
        except Exception as e:
            logger.error(f"❌ Erro ao registrar interação: {e}")
        
        # Atualizar métricas
        self._update_metrics(log_entry)
        
        return interaction_id
    
    def _analyze_interaction(
        self,
        user_query: str,
        bot_response: str,
        metadata: Optional[Dict]
    ) -> Dict:
        """
        Analisa qualidade da interação
        """
        analysis = {
            "query_type": self._classify_query(user_query),
            "response_quality": self._assess_response_quality(bot_response, metadata),
            "has_sources": bool(metadata and metadata.get("fontes")),
            "confidence_level": metadata.get("confianca", 0) if metadata else 0,
            "search_type": metadata.get("tipo_busca", "unknown") if metadata else "unknown",
            "response_complete": len(bot_response) > 100,
            "has_error": "erro" in bot_response.lower() or "desculpe" in bot_response.lower()
        }
        
        return analysis
    
    def _classify_query(self, query: str) -> str:
        """
        Classifica o tipo de pergunta
        """
        query_lower = query.lower()
        
        if any(word in query_lower for word in ["o que é", "o que são", "defina", "definição"]):
            return "definition"
        elif any(word in query_lower for word in ["como", "de que forma", "de que maneira"]):
            return "how_to"
        elif any(word in query_lower for word in ["por que", "porque", "razão", "motivo"]):
            return "why"
        elif any(word in query_lower for word in ["qual", "quais", "quanto", "quantos"]):
            return "which"
        elif any(word in query_lower for word in ["lista", "liste", "exemplos", "opções"]):
            return "list"
        elif "?" in query:
            return "question"
        else:
            return "statement"
    
    def _assess_response_quality(self, response: str, metadata: Optional[Dict]) -> str:
        """
        Avalia qualidade da resposta
        """
        confidence = metadata.get("confianca", 0) if metadata else 0
        has_sources = bool(metadata and metadata.get("fontes"))
        length = len(response)
        
        score = 0
        
        # Pontuação por confiança
        if confidence > 0.8:
            score += 40
        elif confidence > 0.6:
            score += 25
        elif confidence > 0.4:
            score += 10
        
        # Pontuação por fontes
        if has_sources:
            score += 30
        
        # Pontuação por comprimento
        if length > 200:
            score += 20
        elif length > 100:
            score += 10
        
        # Pontuação por estrutura
        if "\n" in response and "**" in response:
            score += 10
        
        if score >= 80:
            return "excellent"
        elif score >= 60:
            return "good"
        elif score >= 40:
            return "average"
        else:
            return "poor"
    
    def _update_metrics(self, log_entry: Dict) -> None:
        """
        Atualiza métricas agregadas
        """
        try:
            # Carregar métricas existentes
            if self.metrics_file.exists():
                with open(self.metrics_file, 'r', encoding='utf-8') as f:
                    metrics = json.load(f)
            else:
                metrics = {
                    "total_interactions": 0,
                    "total_queries": 0,
                    "total_responses": 0,
                    "query_types": {},
                    "response_qualities": {},
                    "search_types": {},
                    "avg_confidence": 0,
                    "avg_query_length": 0,
                    "avg_response_length": 0,
                    "sources_used": 0,
                    "errors_count": 0,
                    "last_updated": None
                }
            
            # Atualizar contadores
            metrics["total_interactions"] += 1
            metrics["total_queries"] += 1
            metrics["total_responses"] += 1
            
            # Atualizar distribuições
            analysis = log_entry["analysis"]
            
            query_type = analysis["query_type"]
            metrics["query_types"][query_type] = metrics["query_types"].get(query_type, 0) + 1
            
            quality = analysis["response_quality"]
            metrics["response_qualities"][quality] = metrics["response_qualities"].get(quality, 0) + 1
            
            search_type = analysis["search_type"]
            metrics["search_types"][search_type] = metrics["search_types"].get(search_type, 0) + 1
            
            # Atualizar médias (média móvel simples)
            n = metrics["total_interactions"]
            old_avg_conf = metrics["avg_confidence"]
            new_conf = analysis["confidence_level"]
            metrics["avg_confidence"] = (old_avg_conf * (n - 1) + new_conf) / n
            
            old_avg_query = metrics["avg_query_length"]
            new_query = log_entry["query_length"]
            metrics["avg_query_length"] = (old_avg_query * (n - 1) + new_query) / n
            
            old_avg_response = metrics["avg_response_length"]
            new_response = log_entry["response_length"]
            metrics["avg_response_length"] = (old_avg_response * (n - 1) + new_response) / n
            
            # Contadores especiais
            if analysis["has_sources"]:
                metrics["sources_used"] += 1
            
            if analysis["has_error"]:
                metrics["errors_count"] += 1
            
            metrics["last_updated"] = datetime.now().isoformat()
            
            # Salvar métricas
            with open(self.metrics_file, 'w', encoding='utf-8') as f:
                json.dump(metrics, f, indent=2, ensure_ascii=False)
            
        except Exception as e:
            logger.error(f"❌ Erro ao atualizar métricas: {e}")
    
    def get_metrics(self) -> Dict:
        """
        Retorna métricas atuais
        """
        if self.metrics_file.exists():
            with open(self.metrics_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        return {}
    
    def get_recent_interactions(self, limit: int = 10) -> List[Dict]:
        """
        Retorna interações recentes
        """
        interactions = []
        
        if not self.main_log_file.exists():
            return interactions
        
        try:
            with open(self.main_log_file, 'r', encoding='utf-8') as f:
                lines = f.readlines()
                
            # Pegar últimas N linhas
            for line in lines[-limit:]:
                interactions.append(json.loads(line))
            
            return list(reversed(interactions))
            
        except Exception as e:
            logger.error(f"❌ Erro ao ler interações: {e}")
            return []
    
    def export_conversations_csv(self, output_file: str = None) -> str:
        """
        Exporta conversas para CSV para análise
        """
        import csv
        
        if output_file is None:
            output_file = self.log_dir / f"export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        
        try:
            with open(self.main_log_file, 'r', encoding='utf-8') as f:
                interactions = [json.loads(line) for line in f]
            
            with open(output_file, 'w', newline='', encoding='utf-8') as csvfile:
                fieldnames = [
                    'timestamp', 'interaction_id', 'user_query', 'bot_response',
                    'query_length', 'response_length', 'confidence', 'search_type',
                    'response_quality', 'has_sources'
                ]
                
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                writer.writeheader()
                
                for interaction in interactions:
                    analysis = interaction.get('analysis', {})
                    metadata = interaction.get('metadata', {})
                    
                    writer.writerow({
                        'timestamp': interaction['timestamp'],
                        'interaction_id': interaction['interaction_id'],
                        'user_query': interaction['user_query'],
                        'bot_response': interaction['bot_response'][:500],  # Truncar
                        'query_length': interaction['query_length'],
                        'response_length': interaction['response_length'],
                        'confidence': analysis.get('confidence_level', 0),
                        'search_type': analysis.get('search_type', 'unknown'),
                        'response_quality': analysis.get('response_quality', 'unknown'),
                        'has_sources': analysis.get('has_sources', False)
                    })
            
            logger.info(f"✓ Conversas exportadas para: {output_file}")
            return str(output_file)
            
        except Exception as e:
            logger.error(f"❌ Erro ao exportar CSV: {e}")
            return ""


# Instância global
_conversation_logger = None

def get_conversation_logger() -> ConversationLogger:
    """
    Retorna instância singleton do logger
    """
    global _conversation_logger
    if _conversation_logger is None:
        _conversation_logger = ConversationLogger()
    return _conversation_logger
