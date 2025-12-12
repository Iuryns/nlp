# health_calculator.py
"""
Calculadora de Métricas de Saúde e Nutrição
Versão TCC: 3.0
"""

import logging
from typing import Dict, Optional, Tuple

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class HealthCalculator:
    """
    Calculadora de métricas de saúde e nutrição
    
    Funcionalidades:
    - Cálculo de IMC (Índice de Massa Corporal)
    - Cálculo de TMB (Taxa Metabólica Basal)
    - Cálculo de GET (Gasto Energético Total)
    - Classificação de IMC
    - Recomendações calóricas
    """
    
    # Constantes para cálculos
    IMC_CATEGORIES = {
        'abaixo_peso': (0, 18.5),
        'peso_normal': (18.5, 24.9),
        'sobrepeso': (25.0, 29.9),
        'obesidade_grau_1': (30.0, 34.9),
        'obesidade_grau_2': (35.0, 39.9),
        'obesidade_grau_3': (40.0, float('inf'))
    }
    
    ACTIVITY_MULTIPLIERS = {
        'Sedentário (pouco ou nenhum exercício)': 1.2,
        'Leve (exercício 1-3 dias/semana)': 1.375,
        'Moderado (exercício 3-5 dias/semana)': 1.55,
        'Intenso (exercício 6-7 dias/semana)': 1.725,
        'Muito Intenso (atleta profissional)': 1.9
    }
    
    def __init__(self):
        """Inicializa calculadora"""
        logger.debug("HealthCalculator inicializado")
    
    def calculate_imc(self, peso: float, altura: float) -> float:
        """
        Calcula IMC (Índice de Massa Corporal)
        
        Args:
            peso: Peso em kg
            altura: Altura em cm
        
        Returns:
            IMC calculado
        
        Fórmula: IMC = peso (kg) / (altura (m))²
        """
        if peso <= 0 or altura <= 0:
            raise ValueError("Peso e altura devem ser valores positivos")
        
        # Converter altura de cm para metros
        altura_metros = altura / 100
        
        # Calcular IMC
        imc = peso / (altura_metros ** 2)
        
        logger.debug(f"IMC calculado: {imc:.2f} (peso={peso}kg, altura={altura}cm)")
        
        return imc
    
    def classify_imc(self, imc: float) -> Tuple[str, str]:
        """
        Classifica o IMC segundo OMS
        
        Args:
            imc: Valor do IMC
        
        Returns:
            Tupla (categoria, descrição)
        """
        if imc < 18.5:
            return ('abaixo_peso', 'Abaixo do Peso')
        elif 18.5 <= imc < 25.0:
            return ('peso_normal', 'Peso Normal')
        elif 25.0 <= imc < 30.0:
            return ('sobrepeso', 'Sobrepeso')
        elif 30.0 <= imc < 35.0:
            return ('obesidade_grau_1', 'Obesidade Grau I')
        elif 35.0 <= imc < 40.0:
            return ('obesidade_grau_2', 'Obesidade Grau II')
        else:
            return ('obesidade_grau_3', 'Obesidade Grau III')
    
    def calculate_tmb(
        self, 
        peso: float, 
        altura: float, 
        idade: int, 
        genero: str
    ) -> float:
        """
        Calcula TMB (Taxa Metabólica Basal) pela fórmula de Harris-Benedict revisada
        
        Args:
            peso: Peso em kg
            altura: Altura em cm
            idade: Idade em anos
            genero: 'Masculino' ou 'Feminino'
        
        Returns:
            TMB em kcal/dia
        
        Fórmulas Harris-Benedict (1984):
        - Homens: TMB = 88.362 + (13.397 × peso) + (4.799 × altura) - (5.677 × idade)
        - Mulheres: TMB = 447.593 + (9.247 × peso) + (3.098 × altura) - (4.330 × idade)
        """
        if peso <= 0 or altura <= 0 or idade <= 0:
            raise ValueError("Valores devem ser positivos")
        
        if genero.lower() in ['masculino', 'homem', 'm']:
            tmb = 88.362 + (13.397 * peso) + (4.799 * altura) - (5.677 * idade)
        elif genero.lower() in ['feminino', 'mulher', 'f']:
            tmb = 447.593 + (9.247 * peso) + (3.098 * altura) - (4.330 * idade)
        else:
            # Usar média para 'Outro'
            tmb_m = 88.362 + (13.397 * peso) + (4.799 * altura) - (5.677 * idade)
            tmb_f = 447.593 + (9.247 * peso) + (3.098 * altura) - (4.330 * idade)
            tmb = (tmb_m + tmb_f) / 2
        
        logger.debug(f"TMB calculada: {tmb:.0f} kcal/dia (gênero={genero})")
        
        return tmb
    
    def calculate_get(
        self,
        peso: float,
        altura: float,
        idade: int,
        genero: str,
        nivel_atividade: str
    ) -> float:
        """
        Calcula GET (Gasto Energético Total) = TMB × Fator de Atividade
        
        Args:
            peso: Peso em kg
            altura: Altura em cm
            idade: Idade em anos
            genero: 'Masculino', 'Feminino' ou 'Outro'
            nivel_atividade: Nível de atividade física
        
        Returns:
            GET em kcal/dia
        """
        # Calcular TMB
        tmb = self.calculate_tmb(peso, altura, idade, genero)
        
        # Obter multiplicador de atividade
        multiplier = self.ACTIVITY_MULTIPLIERS.get(nivel_atividade, 1.2)
        
        # Calcular GET
        get = tmb * multiplier
        
        logger.debug(
            f"GET calculado: {get:.0f} kcal/dia "
            f"(TMB={tmb:.0f}, atividade={nivel_atividade}, mult={multiplier})"
        )
        
        return get
    
    def calculate_caloric_target(
        self,
        peso: float,
        altura: float,
        idade: int,
        genero: str,
        nivel_atividade: str,
        objetivo: str
    ) -> Dict[str, float]:
        """
        Calcula meta calórica baseada no objetivo
        
        Args:
            peso: Peso em kg
            altura: Altura em cm
            idade: Idade em anos
            genero: Gênero
            nivel_atividade: Nível de atividade
            objetivo: Objetivo do usuário
        
        Returns:
            Dicionário com metas calóricas
        """
        # Calcular GET
        get = self.calculate_get(peso, altura, idade, genero, nivel_atividade)
        
        # Ajustar baseado no objetivo
        if 'perder peso' in objetivo.lower():
            # Déficit de 500 kcal/dia = ~0.5kg/semana
            target = get - 500
            deficit = -500
            rate = "~0.5 kg/semana"
        
        elif 'ganhar' in objetivo.lower() and 'massa' in objetivo.lower():
            # Superávit de 300-500 kcal/dia
            target = get + 400
            deficit = 400
            rate = "~0.3 kg/semana"
        
        else:  # Manter peso
            target = get
            deficit = 0
            rate = "manutenção"
        
        # Limites de segurança
        if genero.lower() in ['masculino', 'homem', 'm']:
            min_calories = 1500
        else:
            min_calories = 1200
        
        target = max(target, min_calories)
        
        return {
            'get': get,
            'target': target,
            'deficit': deficit,
            'rate': rate,
            'min_safe': min_calories
        }
    
    def calculate_macros(
        self,
        calorias: float,
        objetivo: str
    ) -> Dict[str, Dict[str, float]]:
        """
        Calcula distribuição de macronutrientes
        
        Args:
            calorias: Total de calorias alvo
            objetivo: Objetivo do usuário
        
        Returns:
            Dicionário com macros em gramas e percentuais
        """
        # Definir percentuais baseados no objetivo
        if 'perder peso' in objetivo.lower():
            # Alta proteína, moderado carb, baixo fat
            protein_pct = 0.30
            carb_pct = 0.40
            fat_pct = 0.30
        
        elif 'ganhar' in objetivo.lower() and 'massa' in objetivo.lower():
            # Alta proteína, alto carb, moderado fat
            protein_pct = 0.25
            carb_pct = 0.50
            fat_pct = 0.25
        
        else:  # Manutenção/saúde geral
            # Balanceado
            protein_pct = 0.25
            carb_pct = 0.45
            fat_pct = 0.30
        
        # Calcular gramas (1g proteína = 4kcal, 1g carb = 4kcal, 1g fat = 9kcal)
        protein_g = (calorias * protein_pct) / 4
        carb_g = (calorias * carb_pct) / 4
        fat_g = (calorias * fat_pct) / 9
        
        return {
            'proteinas': {
                'gramas': protein_g,
                'percentual': protein_pct * 100,
                'calorias': protein_g * 4
            },
            'carboidratos': {
                'gramas': carb_g,
                'percentual': carb_pct * 100,
                'calorias': carb_g * 4
            },
            'gorduras': {
                'gramas': fat_g,
                'percentual': fat_pct * 100,
                'calorias': fat_g * 9
            }
        }
    
    def get_health_metrics(
        self,
        peso: float,
        altura: float,
        idade: int,
        genero: str,
        nivel_atividade: str,
        objetivo: str
    ) -> Dict:
        """
        Calcula todas as métricas de saúde de uma vez
        
        Args:
            peso: Peso em kg
            altura: Altura em cm
            idade: Idade em anos
            genero: Gênero
            nivel_atividade: Nível de atividade
            objetivo: Objetivo
        
        Returns:
            Dicionário completo com todas as métricas
        """
        try:
            # IMC
            imc = self.calculate_imc(peso, altura)
            imc_category, imc_description = self.classify_imc(imc)
            
            # TMB e GET
            tmb = self.calculate_tmb(peso, altura, idade, genero)
            get = self.calculate_get(peso, altura, idade, genero, nivel_atividade)
            
            # Meta calórica
            caloric_target = self.calculate_caloric_target(
                peso, altura, idade, genero, nivel_atividade, objetivo
            )
            
            # Macros
            macros = self.calculate_macros(caloric_target['target'], objetivo)
            
            return {
                'imc': {
                    'valor': imc,
                    'categoria': imc_category,
                    'descricao': imc_description
                },
                'tmb': tmb,
                'get': get,
                'calorias': caloric_target,
                'macros': macros
            }
        
        except Exception as e:
            logger.error(f"Erro ao calcular métricas: {e}")
            return {}

# ============================================================================
# FUNÇÕES AUXILIARES
# ============================================================================

def calculate_water_intake(peso: float) -> float:
    """
    Calcula ingestão diária recomendada de água
    
    Args:
        peso: Peso em kg
    
    Returns:
        Litros de água recomendados por dia
    
    Regra: 35ml por kg de peso corporal
    """
    return (peso * 35) / 1000

def calculate_ideal_weight_range(altura: float, genero: str) -> Tuple[float, float]:
    """
    Calcula faixa de peso ideal baseada no IMC saudável (18.5-24.9)
    
    Args:
        altura: Altura em cm
        genero: Gênero (não usado atualmente, mas disponível para ajustes)
    
    Returns:
        Tupla (peso_minimo, peso_maximo) em kg
    """
    altura_m = altura / 100
    
    peso_min = 18.5 * (altura_m ** 2)
    peso_max = 24.9 * (altura_m ** 2)
    
    return (peso_min, peso_max)

# ============================================================================
# TESTE STANDALONE
# ============================================================================

if __name__ == "__main__":
    """Teste da HealthCalculator"""
    print("=" * 80)
    print("🧪 TESTE DA HEALTH CALCULATOR")
    print("=" * 80)
    
    # Criar calculadora
    calc = HealthCalculator()
    
    # Dados de teste
    peso = 135
    altura = 193
    idade = 32
    genero = "Masculino"
    nivel_atividade = "Sedentário (pouco ou nenhum exercício)"
    objetivo = "Perder peso de forma saudável"
    
    print(f"\n📊 Dados do usuário:")
    print(f"   Peso: {peso} kg")
    print(f"   Altura: {altura} cm")
    print(f"   Idade: {idade} anos")
    print(f"   Gênero: {genero}")
    print(f"   Atividade: {nivel_atividade}")
    print(f"   Objetivo: {objetivo}")
    
    # Calcular métricas
    print("\n🔢 Calculando métricas...")
    metrics = calc.get_health_metrics(peso, altura, idade, genero, nivel_atividade, objetivo)
    
    # Exibir resultados
    print("\n📈 Resultados:")
    print(f"\n   IMC: {metrics['imc']['valor']:.1f} - {metrics['imc']['descricao']}")
    print(f"   TMB: {metrics['tmb']:.0f} kcal/dia")
    print(f"   GET: {metrics['get']:.0f} kcal/dia")
    print(f"   Meta Calórica: {metrics['calorias']['target']:.0f} kcal/dia")
    print(f"   Taxa de perda: {metrics['calorias']['rate']}")
    
    print("\n   Macronutrientes:")
    for macro, values in metrics['macros'].items():
        print(f"      {macro.capitalize()}: {values['gramas']:.0f}g ({values['percentual']:.0f}%)")
    
    # Água recomendada
    agua = calculate_water_intake(peso)
    print(f"\n   Água recomendada: {agua:.1f} litros/dia")
    
    # Faixa de peso ideal
    peso_min, peso_max = calculate_ideal_weight_range(altura, genero)
    print(f"\n   Faixa de peso ideal: {peso_min:.1f} - {peso_max:.1f} kg")
    
    print("\n✅ Teste concluído!")
