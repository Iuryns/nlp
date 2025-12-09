# test_fase1.py
"""
Script de teste para validar melhorias da FASE 1
"""
import logging
from rag_chain import initialize_intelligent_rag_chain
from user_profile import UserProfile

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


def test_query(rag_chain, query: str, expected_strategy: str = None):
    """Testa uma query específica"""
    print("\n" + "="*80)
    print(f"🧪 TESTE: {query}")
    print("="*80)
    
    # Criar contexto de usuário simples
    user_context = """
Nome: Iury
Idade: 30 anos
Peso: 85 kg
Altura: 175 cm
Objetivo: Perder peso de forma saudável
"""
    
    # Processar query
    result = rag_chain.process_query_intelligent(query, user_context)
    
    # Exibir resultados
    print(f"\n📊 RESULTADOS:")
    print(f"   Estratégia: {result['tipo_busca']}")
    print(f"   Confiança: {result['confianca']:.0%}")
    print(f"   Documentos: {result['num_contextos']}")
    print(f"   Fontes: {len(result['fontes'])}")
    
    if result.get('evaluation'):
        eval_info = result['evaluation']
        print(f"   Max Score: {eval_info.get('max_score', 0):.0%}")
        print(f"   Avg Score: {eval_info.get('avg_score', 0):.0%}")
        print(f"   Motivo: {eval_info.get('reason', 'N/A')}")
    
    # Validar expectativa
    if expected_strategy:
        if result['tipo_busca'] == expected_strategy:
            print(f"\n✅ PASSOU: Estratégia esperada '{expected_strategy}'")
        else:
            print(f"\n⚠️ AVISO: Esperado '{expected_strategy}', obteve '{result['tipo_busca']}'")
    
    # Exibir fontes
    print(f"\n📚 FONTES:")
    for fonte in result['fontes']:
        print(f"   - {fonte['filename']} (relevância: {fonte.get('relevance', 1.0):.0%})")
    
    # Preview da resposta
    resposta = result['resposta']
    preview = resposta[:300] + "..." if len(resposta) > 300 else resposta
    print(f"\n💬 RESPOSTA (preview):")
    print(f"   {preview}")
    
    return result


def run_all_tests():
    """Executa bateria completa de testes"""
    
    print("\n" + "#"*80)
    print("# FASE 1 - TESTE DE VALIDAÇÃO DO RAG OTIMIZADO")
    print("#"*80)
    
    # Inicializar RAG
    print("\n🚀 Inicializando RAG Chain...")
    rag_chain = initialize_intelligent_rag_chain()
    
    # Testes
    tests = [
        {
            "query": "Quantas vezes devo comer ao dia?",
            "expected": "hybrid_enriched",
            "description": "Teste de frequência alimentar (deve encontrar no Guia)"
        },
        {
            "query": "Receita de bolo de banana com aveia",
            "expected": "hybrid_enriched",
            "description": "Teste de receita (híbrido esperado)"
        },
        {
            "query": "O que são alimentos in natura?",
            "expected": "docs_primary",
            "description": "Conceito do Guia Alimentar (alta relevância esperada)"
        },
        {
            "query": "Como organizar minhas refeições?",
            "expected": "hybrid_enriched",
            "description": "Organização alimentar (contexto + IA)"
        }
    ]
    
    results = []
    
    for i, test in enumerate(tests, 1):
        print(f"\n\n{'='*80}")
        print(f"TESTE {i}/{len(tests)}: {test['description']}")
        print(f"{'='*80}")
        
        result = test_query(
            rag_chain, 
            test['query'], 
            test.get('expected')
        )
        
        results.append({
            "test": test['description'],
            "query": test['query'],
            "strategy": result['tipo_busca'],
            "confidence": result['confianca'],
            "docs": result['num_contextos'],
            "expected": test.get('expected'),
            "passed": result['tipo_busca'] == test.get('expected')
        })
    
    # Resumo final
    print("\n\n" + "#"*80)
    print("# RESUMO DOS TESTES")
    print("#"*80)
    
    passed = sum(1 for r in results if r.get('passed'))
    total = len(results)
    
    print(f"\n✅ Testes Passados: {passed}/{total} ({passed/total*100:.0f}%)")
    
    for i, r in enumerate(results, 1):
        status = "✅" if r.get('passed') else "⚠️"
        print(f"\n{i}. {status} {r['test']}")
        print(f"   Query: {r['query']}")
        print(f"   Estratégia: {r['strategy']} (esperado: {r.get('expected', 'N/A')})")
        print(f"   Confiança: {r['confidence']:.0%}")
        print(f"   Docs: {r['docs']}")


if __name__ == "__main__":
    run_all_tests()
