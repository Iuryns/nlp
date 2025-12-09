# health_calculator.py
"""
Calculadora de Métricas de Saúde
IMC, TMB, Água Diária, Calorias, etc.
"""
import logging
from typing import Dict, Tuple

logger = logging.getLogger(__name__)


class HealthCalculator:
    """
    Calculadora de métricas de saúde e nutrição
    """
    
    @staticmethod
    def calcular_imc(peso: float, altura: float) -> Tuple[float, str, str]:
        """
        Calcula IMC e retorna classificação
        
        Args:
            peso: Peso em kg
            altura: Altura em cm
        
        Returns:
            (imc, classificacao, mensagem_motivacional)
        """
        altura_m = altura / 100
        imc = peso / (altura_m ** 2)
        
        if imc < 18.5:
            classificacao = "Abaixo do peso"
            mensagem = "💪 Vamos trabalhar para ganhar massa de forma saudável! Você consegue!"
        elif 18.5 <= imc < 25:
            classificacao = "Peso normal"
            mensagem = "🎉 Parabéns! Você está no peso ideal. Continue assim!"
        elif 25 <= imc < 30:
            classificacao = "Sobrepeso"
            mensagem = "💚 Vamos juntos nessa jornada! Pequenas mudanças fazem grande diferença!"
        elif 30 <= imc < 35:
            classificacao = "Obesidade grau I"
            mensagem = "🌟 Você deu o primeiro passo! Estou aqui para te ajudar todos os dias!"
        elif 35 <= imc < 40:
            classificacao = "Obesidade grau II"
            mensagem = "🚀 Sua saúde é prioridade! Vamos transformar sua vida juntos!"
        else:
            classificacao = "Obesidade grau III"
            mensagem = "❤️ Cada dia é uma nova chance! Estou aqui para te apoiar sempre!"
        
        return round(imc, 2), classificacao, mensagem
    
    @staticmethod
    def calcular_agua_diaria(peso: float, nivel_atividade: str = "moderado") -> Tuple[int, str]:
        """
        Calcula quantidade de água diária recomendada
        
        Args:
            peso: Peso em kg
            nivel_atividade: sedentario, leve, moderado, intenso
        
        Returns:
            (ml_agua, mensagem)
        """
        # Fórmula base: 35ml por kg
        agua_base = peso * 35
        
        # Ajuste por atividade física
        multiplicador = {
            "sedentario": 1.0,
            "leve": 1.1,
            "moderado": 1.2,
            "intenso": 1.3
        }
        
        agua_total = int(agua_base * multiplicador.get(nivel_atividade, 1.0))
        
        mensagem = f"💧 Sua meta é beber {agua_total}ml de água por dia! Vamos hidratar! 🌊"
        
        return agua_total, mensagem
    
    @staticmethod
    def calcular_tmb(peso: float, altura: float, idade: int, genero: str) -> Tuple[int, str]:
        """
        Calcula Taxa Metabólica Basal (TMB) usando fórmula de Harris-Benedict
        
        Args:
            peso: kg
            altura: cm
            idade: anos
            genero: masculino ou feminino
        
        Returns:
            (tmb_kcal, mensagem)
        """
        if genero.lower() in ["masculino", "homem", "m"]:
            tmb = 88.362 + (13.397 * peso) + (4.799 * altura) - (5.677 * idade)
        else:
            tmb = 447.593 + (9.247 * peso) + (3.098 * altura) - (4.330 * idade)
        
        tmb_int = int(tmb)
        mensagem = f"🔥 Seu corpo queima {tmb_int} kcal em repouso! Incrível, né?"
        
        return tmb_int, mensagem
    
    @staticmethod
    def calcular_calorias_objetivo(tmb: int, nivel_atividade: str, objetivo: str) -> Tuple[int, str]:
        """
        Calcula calorias diárias baseadas no objetivo
        
        Args:
            tmb: Taxa Metabólica Basal
            nivel_atividade: sedentario, leve, moderado, intenso
            objetivo: perder_peso, manter_peso, ganhar_peso, ganhar_massa
        
        Returns:
            (calorias_diarias, mensagem)
        """
        # Fator de atividade
        fator = {
            "sedentario": 1.2,
            "leve": 1.375,
            "moderado": 1.55,
            "intenso": 1.725
        }
        
        calorias_manutencao = int(tmb * fator.get(nivel_atividade, 1.2))
        
        # Ajuste por objetivo
        if objetivo.lower() in ["perder_peso", "perder peso", "emagrecer"]:
            calorias = calorias_manutencao - 500
            mensagem = f"🎯 Para perder peso de forma saudável: {calorias} kcal/dia"
        elif objetivo.lower() in ["ganhar_peso", "ganhar peso", "engordar"]:
            calorias = calorias_manutencao + 300
            mensagem = f"📈 Para ganhar peso de forma saudável: {calorias} kcal/dia"
        elif objetivo.lower() in ["ganhar_massa", "hipertrofia", "ganhar massa muscular"]:
            calorias = calorias_manutencao + 400
            mensagem = f"💪 Para ganhar massa muscular: {calorias} kcal/dia"
        else:
            calorias = calorias_manutencao
            mensagem = f"⚖️ Para manter o peso: {calorias} kcal/dia"
        
        return calorias, mensagem
    
    @staticmethod
    def get_dica_motivacional(objetivo: str) -> str:
        """
        Retorna dica motivacional baseada no objetivo
        """
        dicas = {
            "perder_peso": [
                "🌟 Lembre-se: Você não precisa ser perfeito, só precisa ser consistente!",
                "💚 Cada escolha saudável é uma vitória! Celebre seus pequenos progressos!",
                "🚀 Transformação leva tempo. Confie no processo e em você mesmo!",
                "✨ Você é mais forte do que pensa! Cada dia é um novo começo!",
                "🎯 Foco no progresso, não na perfeição! Você está indo muito bem!"
            ],
            "ganhar_massa": [
                "💪 Músculos não crescem da noite pro dia, mas com consistência você chega lá!",
                "🔥 Cada treino te deixa mais forte! Continue firme!",
                "🏋️ Proteína + treino + descanso = Ganhos garantidos!",
                "⚡ Seus músculos estão crescendo! Mantenha o foco!",
                "🎯 Massa muscular é construída com paciência e dedicação!"
            ],
            "manter_peso": [
                "⚖️ Equilíbrio é a chave! Você está fazendo ótimo!",
                "🌈 Manter o peso também é uma grande conquista!",
                "💚 Continue com seus hábitos saudáveis!",
                "✨ Consistência é seu superpoder!",
                "🎉 Parabéns por cuidar da sua saúde todos os dias!"
            ]
        }
        
        import random
        objetivo_key = objetivo.lower().replace(" ", "_")
        
        if "perder" in objetivo_key or "emagrecer" in objetivo_key:
            return random.choice(dicas["perder_peso"])
        elif "ganhar" in objetivo_key or "massa" in objetivo_key:
            return random.choice(dicas["ganhar_massa"])
        else:
            return random.choice(dicas["manter_peso"])
