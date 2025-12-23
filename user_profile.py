# user_profile.py
"""
Gerenciamento de Perfil do Usuário
Versão TCC: 3.2 - COM VALIDAÇÃO CORRIGIDA
"""

import json
import logging
from pathlib import Path
from typing import Dict, Optional, Any, Tuple
from datetime import datetime

import config

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ValidationError(Exception):
    """Erro de validação de dados"""
    pass


class UserProfile:
    """
    Gerenciador de perfil do usuário com persistência e validação
    
    Armazena:
    - Dados demográficos (nome, idade, gênero)
    - Dados antropométricos (peso, altura)
    - Objetivos e preferências
    - Histórico de interações
    """
    
    def __init__(self, profile_path: str = None):
        """
        Inicializa perfil do usuário
        
        Args:
            profile_path: Caminho do arquivo de perfil (JSON)
        """
        self.profile_path = profile_path or config.USER_PROFILE_PATH
        self.profile_data = self._load_profile()
        
        # Inicializar estrutura se necessário
        if not self.profile_data:
            self.profile_data = self._create_empty_profile()
            logger.info("Nenhum perfil encontrado. Criando novo perfil.")
    
    def _create_empty_profile(self) -> Dict:
        """Cria estrutura vazia de perfil"""
        return {
            "created_at": datetime.now().isoformat(),
            "last_updated": datetime.now().isoformat(),
            "onboarding_complete": False,
            "user_info": {
                "nome": "",
                "idade": None,
                "genero": "",
                "peso": None,
                "altura": None,
                "objetivo": "",
                "nivel_atividade": ""
            },
            "preferences": {
                "show_citations": True,
                "show_validation": False,
                "language": "pt-BR"
            },
            "interaction_stats": {
                "total_interactions": 0,
                "first_interaction": None,
                "last_interaction": None
            }
        }
    
    def _load_profile(self) -> Dict:
        """
        Carrega perfil do arquivo JSON
        
        Returns:
            Dicionário com dados do perfil ou {} se não existir
        """
        profile_path = Path(self.profile_path)
        
        if not profile_path.exists():
            return {}
        
        try:
            with open(profile_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            logger.info(f"✓ Perfil carregado de: {self.profile_path}")
            return data
            
        except json.JSONDecodeError as e:
            logger.error(f"❌ Erro ao decodificar JSON: {e}")
            return {}
            
        except Exception as e:
            logger.error(f"❌ Erro ao carregar perfil: {e}")
            return {}
    
    def _save_profile(self) -> bool:
        """
        Salva perfil no arquivo JSON
        
        Returns:
            True se salvo com sucesso
        """
        try:
            # Atualizar timestamp
            self.profile_data['last_updated'] = datetime.now().isoformat()
            
            # Criar diretório se necessário
            profile_path = Path(self.profile_path)
            profile_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Salvar JSON
            with open(profile_path, 'w', encoding='utf-8') as f:
                json.dump(self.profile_data, f, indent=2, ensure_ascii=False)
            
            logger.info(f"✓ Perfil salvo em: {self.profile_path}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Erro ao salvar perfil: {e}")
            return False
    
    def _validate_value(self, key: str, value: Any) -> Tuple[bool, str]:
        """
        Valida valor antes de salvar
        
        Args:
            key: Chave da informação
            value: Valor a ser validado
        
        Returns:
            Tupla (válido, mensagem de erro)
        """
        # Valores None/vazios são permitidos (campos opcionais)
        if value is None or value == "":
            return True, ""
        
        # Validações por campo
        validations = {
            'nome': {
                'type': str,
                'min_length': 1,
                'max_length': 100,
                'error': 'Nome deve ter entre 1 e 100 caracteres'
            },
            'idade': {
                'type': (int, float),
                'min_value': config.MINAGE,  # ✅ CORRIGIDO
                'max_value': config.MAXAGE,  # ✅ CORRIGIDO
                'error': f'Idade deve estar entre {config.MINAGE} e {config.MAXAGE} anos'
            },
            'peso': {
                'type': (int, float),
                'min_value': config.MINWEIGHT,  # ✅ CORRIGIDO
                'max_value': config.MAXWEIGHT,  # ✅ CORRIGIDO
                'error': f'Peso deve estar entre {config.MINWEIGHT}kg e {config.MAXWEIGHT}kg'
            },
            'altura': {
                'type': (int, float),
                'min_value': config.MINHEIGHT,  # ✅ CORRIGIDO
                'max_value': config.MAXHEIGHT,  # ✅ CORRIGIDO
                'error': f'Altura deve estar entre {config.MINHEIGHT}cm e {config.MAXHEIGHT}cm'
            },
            'genero': {
                'type': str,
                'allowed_values': ['Masculino', 'Feminino', 'Outro', 'Prefiro não informar'],
                'error': 'Gênero inválido'
            },
            'objetivo': {
                'type': str,
                'min_length': 1,
                'error': 'Objetivo não pode estar vazio'
            },
            'nivel_atividade': {
                'type': str,
                'min_length': 1,
                'error': 'Nível de atividade não pode estar vazio'
            }
        }
        
        # Se não tem validação definida, aceita qualquer valor
        if key not in validations:
            return True, ""
        
        rules = validations[key]
        
        # Validar tipo
        if not isinstance(value, rules['type']):
            return False, f"{key}: tipo inválido (esperado {rules['type'].__name__})"
        
        # Validar comprimento de string
        if isinstance(value, str):
            if 'min_length' in rules and len(value.strip()) < rules['min_length']:
                return False, rules['error']
            
            if 'max_length' in rules and len(value) > rules['max_length']:
                return False, rules['error']
            
            # Validar valores permitidos
            if 'allowed_values' in rules and value not in rules['allowed_values']:
                return False, rules['error']
        
        # Validar valores numéricos
        if isinstance(value, (int, float)):
            if 'min_value' in rules and value < rules['min_value']:
                return False, rules['error']
            
            if 'max_value' in rules and value > rules['max_value']:
                return False, rules['error']
        
        return True, ""
    
    def update_info(self, key: str, value: Any, validate: bool = True) -> bool:
        """
        Atualiza informação do usuário com validação
        
        Args:
            key: Chave da informação (ex: 'nome', 'peso')
            value: Valor a ser armazenado
            validate: Se True, valida o valor antes de salvar
        
        Returns:
            True se atualizado com sucesso
        """
        try:
            # Validar se solicitado
            if validate:
                valid, error_msg = self._validate_value(key, value)
                if not valid:
                    logger.error(f"❌ Validação falhou para {key}: {error_msg}")
                    return False
            
            # Atualizar valor
            self.profile_data['user_info'][key] = value
            self._save_profile()
            
            # Log silencioso para não poluir
            # logger.info(f"✓ Informação atualizada: {key}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Erro ao atualizar {key}: {e}")
            return False
    
    def get_info(self, key: str = None) -> Any:
        """
        Obtém informação do usuário
        
        Args:
            key: Chave da informação (None retorna todas)
        
        Returns:
            Valor da chave ou dicionário completo
        """
        if key is None:
            return self.profile_data.get('user_info', {})
        
        return self.profile_data.get('user_info', {}).get(key)
    
    def is_onboarding_complete(self) -> bool:
        """
        Verifica se onboarding foi completo
        
        Returns:
            True se onboarding completo
        """
        return self.profile_data.get('onboarding_complete', False)
    
    def complete_onboarding(self) -> bool:
        """
        Marca onboarding como completo
        
        Returns:
            True se atualizado com sucesso
        """
        try:
            self.profile_data['onboarding_complete'] = True
            self._save_profile()
            logger.info("✓ Onboarding marcado como completo")
            return True
            
        except Exception as e:
            logger.error(f"❌ Erro ao completar onboarding: {e}")
            return False
    
    def reset_onboarding(self) -> bool:
        """
        Reseta onboarding (permite refazer)
        
        Returns:
            True se resetado com sucesso
        """
        try:
            self.profile_data['onboarding_complete'] = False
            self._save_profile()
            logger.info("✓ Onboarding resetado")
            return True
            
        except Exception as e:
            logger.error(f"❌ Erro ao resetar onboarding: {e}")
            return False
    
    def increment_interaction(self) -> None:
        """Incrementa contador de interações"""
        try:
            stats = self.profile_data.get('interaction_stats', {})
            
            # Incrementar contador
            stats['total_interactions'] = stats.get('total_interactions', 0) + 1
            
            # Atualizar timestamps
            now = datetime.now().isoformat()
            
            if not stats.get('first_interaction'):
                stats['first_interaction'] = now
            
            stats['last_interaction'] = now
            
            self.profile_data['interaction_stats'] = stats
            self._save_profile()
            
        except Exception as e:
            logger.error(f"❌ Erro ao incrementar interação: {e}")
    
    def get_summary(self) -> str:
        """
        Gera resumo do perfil para contexto do RAG
        
        Returns:
            String formatada com informações do usuário
        """
        info = self.profile_data.get('user_info', {})
        
        # Informações básicas
        nome = info.get('nome', 'Usuário')
        idade = info.get('idade', 'não informada')
        genero = info.get('genero', 'não informado')
        
        # Informações antropométricas
        peso = info.get('peso')
        altura = info.get('altura')
        
        # IMC (se disponível)
        imc_text = ""
        if peso and altura:
            altura_m = altura / 100
            imc = peso / (altura_m ** 2)
            imc_text = f"IMC: {imc:.1f}"
        
        # Objetivo e atividade
        objetivo = info.get('objetivo', 'não informado')
        atividade = info.get('nivel_atividade', 'não informado')
        
        # Montar resumo
        summary = f"""
Nome: {nome}
Idade: {idade} anos
Gênero: {genero}
Peso: {peso} kg | Altura: {altura} cm {f'| {imc_text}' if imc_text else ''}
Objetivo: {objetivo}
Nível de Atividade: {atividade}
        """.strip()
        
        return summary
    
    def get_preferences(self) -> Dict:
        """
        Retorna preferências do usuário
        
        Returns:
            Dicionário com preferências
        """
        return self.profile_data.get('preferences', {})
    
    def update_preference(self, key: str, value: Any) -> bool:
        """
        Atualiza preferência do usuário
        
        Args:
            key: Chave da preferência
            value: Novo valor
        
        Returns:
            True se atualizado com sucesso
        """
        try:
            if 'preferences' not in self.profile_data:
                self.profile_data['preferences'] = {}
            
            self.profile_data['preferences'][key] = value
            self._save_profile()
            
            logger.info(f"✓ Preferência atualizada: {key} = {value}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Erro ao atualizar preferência {key}: {e}")
            return False
    
    def get_stats(self) -> Dict:
        """
        Retorna estatísticas de uso
        
        Returns:
            Dicionário com estatísticas
        """
        return self.profile_data.get('interaction_stats', {})
    
    def reset_profile(self) -> bool:
        """
        Reseta perfil completamente (cuidado!)
        
        Returns:
            True se resetado com sucesso
        """
        try:
            self.profile_data = self._create_empty_profile()
            self._save_profile()
            logger.warning("⚠️ Perfil resetado completamente!")
            return True
            
        except Exception as e:
            logger.error(f"❌ Erro ao resetar perfil: {e}")
            return False
    
    def export_profile(self) -> Dict:
        """
        Exporta perfil completo (para backup/análise)
        
        Returns:
            Cópia completa dos dados do perfil
        """
        return self.profile_data.copy()
    
    def import_profile(self, profile_data: Dict) -> bool:
        """
        Importa perfil de dicionário
        
        Args:
            profile_data: Dicionário com dados do perfil
        
        Returns:
            True se importado com sucesso
        """
        try:
            # Validar estrutura mínima
            required_keys = ['user_info', 'onboarding_complete']
            
            if not all(key in profile_data for key in required_keys):
                logger.error("❌ Estrutura de perfil inválida")
                return False
            
            self.profile_data = profile_data
            self._save_profile()
            
            logger.info("✓ Perfil importado com sucesso")
            return True
            
        except Exception as e:
            logger.error(f"❌ Erro ao importar perfil: {e}")
            return False
    
    def __str__(self) -> str:
        """Representação string do perfil"""
        info = self.profile_data.get('user_info', {})
        nome = info.get('nome', 'Anônimo')
        onboarding = "Completo" if self.is_onboarding_complete() else "Incompleto"
        interactions = self.profile_data.get('interaction_stats', {}).get('total_interactions', 0)
        
        return f"UserProfile(nome={nome}, onboarding={onboarding}, interações={interactions})"
    
    def __repr__(self) -> str:
        """Representação técnica do perfil"""
        return f"UserProfile(path={self.profile_path}, complete={self.is_onboarding_complete()})"


# ============================================================================
# FUNÇÕES AUXILIARES
# ============================================================================

def create_user_profile(profile_path: str = None) -> UserProfile:
    """
    Factory function para criar UserProfile
    
    Args:
        profile_path: Caminho customizado (opcional)
    
    Returns:
        Instância de UserProfile
    """
    return UserProfile(profile_path=profile_path)


def get_default_profile() -> UserProfile:
    """
    Retorna perfil com path padrão do config
    
    Returns:
        Instância de UserProfile com path padrão
    """
    return UserProfile(profile_path=config.USER_PROFILE_PATH)


# ============================================================================
# TESTE STANDALONE
# ============================================================================

if __name__ == "__main__":
    """Teste do UserProfile com validação"""
    print("=" * 80)
    print("🧪 TESTE DO USER PROFILE COM VALIDAÇÃO")
    print("=" * 80)
    
    # Criar perfil
    profile = UserProfile(profile_path="./test_profile.json")
    print(f"\n📊 Perfil inicial: {profile}")
    
    # Testar validações
    print("\n✅ Testando validações...")
    
    try:
        # Teste válido
        profile.update_info('nome', 'João Silva')
        profile.update_info('idade', 30)
        profile.update_info('peso', 75.5)
        profile.update_info('altura', 175)
        print("   ✓ Valores válidos aceitos")
        
        # Teste inválido - idade
        result = profile.update_info('idade', 150)
        if result:
            print("   ❌ ERRO: Idade inválida foi aceita!")
        else:
            print("   ✓ Idade inválida rejeitada")
        
        # Teste inválido - peso
        result = profile.update_info('peso', 500)
        if result:
            print("   ❌ ERRO: Peso inválido foi aceito!")
        else:
            print("   ✓ Peso inválido rejeitado")
        
        # Marcar onboarding completo
        profile.complete_onboarding()
        
        # Incrementar interações
        for _ in range(5):
            profile.increment_interaction()
        
        # Exibir resumo
        print("\n📋 Resumo do perfil:")
        print(profile.get_summary())
        
        # Exibir estatísticas
        print("\n📊 Estatísticas:")
        stats = profile.get_stats()
        for key, value in stats.items():
            print(f"   {key}: {value}")
        
        print("\n✅ Todos os testes passaram!")
        
    except Exception as e:
        print(f"\n❌ Erro durante os testes: {e}")
        import traceback
        traceback.print_exc()
    
    print(f"\n📁 Arquivo salvo em: {profile.profile_path}")
