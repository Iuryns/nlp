# user_profile.py
"""
Gerenciamento de Perfil do Usuário com Persistência
Armazena informações personalizadas e histórico
"""
import json
import os
from pathlib import Path
from datetime import datetime, date
from typing import Dict, Optional, List
import logging

logger = logging.getLogger(__name__)


class UserProfile:
    """
    Classe para gerenciar o perfil do usuário
    """
    
    def __init__(self, profile_path: str = "./user_profile.json"):
        self.profile_path = profile_path
        self.data = self.load_profile()
    
    def load_profile(self) -> Dict:
        """Carrega o perfil do usuário do arquivo"""
        if os.path.exists(self.profile_path):
            try:
                with open(self.profile_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    logger.info("✓ Perfil do usuário carregado")
                    return data
            except Exception as e:
                logger.error(f"Erro ao carregar perfil: {e}")
                return self._get_default_profile()
        else:
            logger.info("Nenhum perfil encontrado. Criando novo perfil.")
            return self._get_default_profile()
    
    def _get_default_profile(self) -> Dict:
        """Retorna perfil padrão"""
        return {
            "basic_info": {
                "nome": None,
                "idade": None,
                "genero": None,
                "peso": None,  # kg
                "altura": None,  # cm
                "objetivo": None
            },
            "health_metrics": {
                "imc": None,
                "classificacao_imc": None,
                "agua_diaria": None,  # litros
                "tmb": None,  # Taxa Metabólica Basal
                "calorias_objetivo": None
            },
            "preferences": {
                "lembretes_agua": True,
                "intervalo_lembrete": 60,  # minutos
                "hora_inicio": "08:00",
                "hora_fim": "22:00"
            },
            "history": {
                "data_criacao": None,
                "ultima_atualizacao": None,
                "total_interacoes": 0,
                "agua_consumida_hoje": 0,  # ml
                "ultima_agua": None
            },
            "completed_onboarding": False
        }
    
    def save_profile(self) -> bool:
        """Salva o perfil do usuário"""
        try:
            self.data["history"]["ultima_atualizacao"] = datetime.now().isoformat()
            with open(self.profile_path, 'w', encoding='utf-8') as f:
                json.dump(self.data, f, indent=2, ensure_ascii=False)
            logger.info("✓ Perfil salvo com sucesso")
            return True
        except Exception as e:
            logger.error(f"Erro ao salvar perfil: {e}")
            return False
    
    def update_basic_info(self, **kwargs) -> None:
        """Atualiza informações básicas"""
        for key, value in kwargs.items():
            if key in self.data["basic_info"]:
                self.data["basic_info"][key] = value
        
        if not self.data["history"]["data_criacao"]:
            self.data["history"]["data_criacao"] = datetime.now().isoformat()
        
        self.save_profile()
    
    def update_health_metrics(self, **kwargs) -> None:
        """Atualiza métricas de saúde"""
        for key, value in kwargs.items():
            if key in self.data["health_metrics"]:
                self.data["health_metrics"][key] = value
        self.save_profile()
    
    def update_preferences(self, **kwargs) -> None:
        """Atualiza preferências"""
        for key, value in kwargs.items():
            if key in self.data["preferences"]:
                self.data["preferences"][key] = value
        self.save_profile()
    
    def complete_onboarding(self) -> None:
        """Marca onboarding como completo"""
        self.data["completed_onboarding"] = True
        self.save_profile()
    
    def is_onboarding_complete(self) -> bool:
        """Verifica se onboarding foi completado"""
        return self.data.get("completed_onboarding", False)
    
    def increment_interaction(self) -> None:
        """Incrementa contador de interações"""
        self.data["history"]["total_interacoes"] += 1
        self.save_profile()
    
    def log_water_intake(self, ml: int) -> None:
        """Registra consumo de água"""
        today = date.today().isoformat()
        
        # Resetar se for novo dia
        if self.data["history"].get("ultima_agua_data") != today:
            self.data["history"]["agua_consumida_hoje"] = 0
        
        self.data["history"]["agua_consumida_hoje"] += ml
        self.data["history"]["ultima_agua"] = datetime.now().isoformat()
        self.data["history"]["ultima_agua_data"] = today
        self.save_profile()
    
    def get_water_progress(self) -> Dict:
        """Retorna progresso de consumo de água"""
        objetivo = self.data["health_metrics"].get("agua_diaria", 2000)  # ml
        consumido = self.data["history"].get("agua_consumida_hoje", 0)
        progresso = (consumido / objetivo * 100) if objetivo > 0 else 0
        
        return {
            "objetivo_ml": objetivo,
            "consumido_ml": consumido,
            "faltando_ml": max(0, objetivo - consumido),
            "progresso_pct": min(100, progresso)
        }
    
    def get_summary(self) -> str:
        """Retorna resumo do perfil para contexto do chatbot"""
        info = self.data["basic_info"]
        metrics = self.data["health_metrics"]
        
        if not info.get("nome"):
            return "Usuário novo sem perfil configurado."
        
        summary = f"""
Perfil do Usuário:
- Nome: {info.get('nome', 'N/A')}
- Idade: {info.get('idade', 'N/A')} anos
- Peso: {info.get('peso', 'N/A')} kg
- Altura: {info.get('altura', 'N/A')} cm
- Objetivo: {info.get('objetivo', 'N/A')}
- IMC: {metrics.get('imc', 'N/A')} ({metrics.get('classificacao_imc', 'N/A')})
- Água diária recomendada: {metrics.get('agua_diaria', 'N/A')} ml
- Taxa Metabólica Basal: {metrics.get('tmb', 'N/A')} kcal/dia
"""
        return summary.strip()
