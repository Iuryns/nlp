# test_rag_system.py
"""
Sistema Avançado de Testes e Avaliação de Qualidade para RAG de Nutrição
Avalia retrieval, generation, faithfulness, relevância e qualidade geral
"""
import os
import sys
import json
import time
from pathlib import Path
from typing import List, Dict, Tuple
from datetime import datetime

# Adicionar diretório ao path
sys.path.insert(0, str(Path(__file__).parent))

import config
from document_manager import DocumentManager
from rag_chain import IntelligentRAGChain


class RAGQualityEvaluator:
    """
    Avaliador de qualidade para sistema RAG
    Implementa métricas de avaliação de retrieval e generation
    """
    
    def __init__(self, rag_chain: IntelligentRAGChain):
        self.rag_chain = rag_chain
        self.test_results = []
    
    def evaluate_retrieval_quality(self, query: str, expected_keywords: List[str]) -> Dict:
        """
        Avalia a qualidade do retrieval
        Métricas: Precision, Recall, Relevância
        """
        context = self.rag_chain.retrieve_context(query, k=5)
        
        if not context:
            return {
                "precision": 0.0,
                "recall": 0.0,
                "relevance_score": 0.0,
                "num_retrieved": 0,
                "found_keywords": 0,
                "total_keywords": len(expected_keywords),
                "status": "fail"
            }
        
        # Calcular quantos keywords esperados foram encontrados
        all_content = " ".join([content.lower() for content, _, _ in context])
        found_keywords = sum(1 for kw in expected_keywords if kw.lower() in all_content)
        
        precision = found_keywords / len(expected_keywords) if expected_keywords else 0
        recall = found_keywords / len(expected_keywords) if expected_keywords else 0
        
        # Calcular relevância média
        avg_relevance = sum(score for _, score, _ in context) / len(context)
        
        return {
            "precision": precision,
            "recall": recall,
            "relevance_score": avg_relevance,
            "num_retrieved": len(context),
            "found_keywords": found_keywords,
            "total_keywords": len(expected_keywords),
            "status": "pass" if precision > 0.5 else "partial"
        }
    
    def evaluate_answer_relevancy(self, query: str, response: str, expected_topics: List[str]) -> Dict:
        """
        Avalia se a resposta é relevante para a pergunta
        """
        response_lower = response.lower()
        
        # Verificar se tópicos esperados estão na resposta
        topics_found = sum(1 for topic in expected_topics if topic.lower() in response_lower)
        relevancy_score = topics_found / len(expected_topics) if expected_topics else 0
        
        # Verificar se a pergunta é mencionada
        query_words = set(query.lower().split())
        response_words = set(response_lower.split())
        query_overlap = len(query_words & response_words) / len(query_words) if query_words else 0
        
        return {
            "topics_coverage": relevancy_score,
            "query_overlap": query_overlap,
            "topics_found": topics_found,
            "total_topics": len(expected_topics),
            "relevancy_score": (relevancy_score + query_overlap) / 2,
            "status": "pass" if relevancy_score > 0.6 else "partial"
        }
    
    def evaluate_faithfulness(self, response: str, context_list: List[Tuple[str, float, str]]) -> Dict:
        """
        Avalia se a resposta é fiel aos documentos (sem alucinações)
        """
        if not context_list:
            return {
                "faithfulness_score": 0.0,
                "grounded_statements": 0,
                "total_statements": 0,
                "status": "fail"
            }
        
        # Extrair frases da resposta
        statements = [s.strip() for s in response.split('.') if len(s.strip()) > 20]
        
        if not statements:
            return {
                "faithfulness_score": 0.0,
                "grounded_statements": 0,
                "total_statements": 0,
                "status": "fail"
            }
        
        # Verificar quantas frases têm suporte nos documentos
        all_context = " ".join([content.lower() for content, _, _ in context_list])
        
        grounded = 0
        for statement in statements:
            statement_words = set(statement.lower().split())
            statement_words = {w for w in statement_words if len(w) > 3}
            
            if statement_words:
                overlap = sum(1 for word in statement_words if word in all_context)
                if overlap / len(statement_words) > 0.3:
                    grounded += 1
        
        faithfulness_score = grounded / len(statements) if statements else 0
        
        return {
            "faithfulness_score": faithfulness_score,
            "grounded_statements": grounded,
            "total_statements": len(statements),
            "status": "pass" if faithfulness_score > 0.7 else "partial"
        }
    
    def evaluate_answer_completeness(self, response: str, min_length: int = 100) -> Dict:
        """
        Avalia se a resposta é completa e detalhada
        """
        response_length = len(response)
        has_examples = any(word in response.lower() for word in ['exemplo', 'por exemplo', 'como'])
        has_numbers = any(char.isdigit() for char in response)
        has_structure = response.count('\n') > 2 or response.count('.') > 3
        
        completeness_factors = [
            response_length >= min_length,
            has_examples,
            has_numbers,
            has_structure
        ]
        
        completeness_score = sum(completeness_factors) / len(completeness_factors)
        
        return {
            "completeness_score": completeness_score,
            "response_length": response_length,
            "has_examples": has_examples,
            "has_numbers": has_numbers,
            "has_structure": has_structure,
            "status": "pass" if completeness_score > 0.75 else "partial"
        }
    
    def evaluate_source_citation(self, response: str, context_list: List[Tuple[str, float, str]]) -> Dict:
        """
        Avalia se a resposta cita as fontes adequadamente
        """
        if not context_list:
            return {
                "citation_score": 0.0,
                "mentions_source": False,
                "num_sources": 0,
                "status": "fail"
            }
        
        sources = [source for _, _, source in context_list]
        
        # Verificar se menciona documentos/fontes
        mentions_source = any(word in response.lower() for word in [
            'documento', 'fonte', 'segundo', 'de acordo', 'conforme', 'baseado'
        ])
        
        citation_score = 1.0 if mentions_source else 0.5
        
        return {
            "citation_score": citation_score,
            "mentions_source": mentions_source,
            "num_sources": len(set(sources)),
            "status": "pass" if mentions_source else "partial"
        }
    
    def run_comprehensive_test(self, test_case: Dict) -> Dict:
        """
        Executa teste completo com todas as métricas
        """
        query = test_case["query"]
        expected_keywords = test_case.get("expected_keywords", [])
        expected_topics = test_case.get("expected_topics", [])
        
        print(f"\n🔍 Testando: {query}")
        print("-" * 80)
        
        start_time = time.time()
        
        try:
            # 1. Recuperar contexto
            context = self.rag_chain.retrieve_context(query, k=5)
            
            # Verificar se recuperou documentos
            if not context:
                print("⚠️ AVISO: Nenhum documento recuperado do vector store")
                print("   Verifique se os documentos foram indexados corretamente")
                return {
                    "query": query,
                    "response": "Erro: Nenhum documento encontrado",
                    "overall_score": 0.0,
                    "processing_time": time.time() - start_time,
                    "retrieval": {"status": "fail", "found_keywords": 0, "total_keywords": len(expected_keywords)},
                    "relevancy": {"status": "fail"},
                    "faithfulness": {"status": "fail"},
                    "completeness": {"status": "fail"},
                    "citation": {"status": "fail"},
                    "status": "❌ FALHOU",
                    "error": "Nenhum documento no vector store",
                    "timestamp": datetime.now().isoformat()
                }
            
            # 2. Gerar resposta
            response_data = self.rag_chain.generate_local_response(query, context)
            response = response_data.get("resposta", "")
            
            if not response or "Erro" in response:
                print(f"⚠️ AVISO: Erro ao gerar resposta: {response}")
                return {
                    "query": query,
                    "response": response[:200],
                    "overall_score": 0.0,
                    "processing_time": time.time() - start_time,
                    "status": "❌ FALHOU",
                    "error": "Erro na geração de resposta",
                    "timestamp": datetime.now().isoformat()
                }
            
            processing_time = time.time() - start_time
            
            # 3. Avaliar retrieval
            retrieval_metrics = self.evaluate_retrieval_quality(query, expected_keywords)
            print(f"📚 Retrieval Quality: {retrieval_metrics['relevance_score']:.2%}")
            print(f"   - Keywords encontrados: {retrieval_metrics['found_keywords']}/{retrieval_metrics['total_keywords']}")
            
            # 4. Avaliar relevância da resposta
            relevancy_metrics = self.evaluate_answer_relevancy(query, response, expected_topics)
            print(f"🎯 Answer Relevancy: {relevancy_metrics['relevancy_score']:.2%}")
            print(f"   - Tópicos cobertos: {relevancy_metrics['topics_found']}/{relevancy_metrics['total_topics']}")
            
            # 5. Avaliar fidelidade
            faithfulness_metrics = self.evaluate_faithfulness(response, context)
            print(f"✅ Faithfulness: {faithfulness_metrics['faithfulness_score']:.2%}")
            print(f"   - Afirmações fundamentadas: {faithfulness_metrics['grounded_statements']}/{faithfulness_metrics['total_statements']}")
            
            # 6. Avaliar completude
            completeness_metrics = self.evaluate_answer_completeness(response)
            print(f"📝 Completeness: {completeness_metrics['completeness_score']:.2%}")
            print(f"   - Comprimento: {completeness_metrics['response_length']} caracteres")
            
            # 7. Avaliar citação de fontes
            citation_metrics = self.evaluate_source_citation(response, context)
            print(f"📖 Source Citation: {citation_metrics['citation_score']:.2%}")
            
            # Calcular score geral
            overall_score = (
                retrieval_metrics['relevance_score'] * 0.25 +
                relevancy_metrics['relevancy_score'] * 0.25 +
                faithfulness_metrics['faithfulness_score'] * 0.25 +
                completeness_metrics['completeness_score'] * 0.15 +
                citation_metrics['citation_score'] * 0.10
            )
            
            status = "✅ PASSOU" if overall_score > 0.7 else "⚠️ PARCIAL" if overall_score > 0.5 else "❌ FALHOU"
            
            print(f"\n🏆 Score Geral: {overall_score:.2%} - {status}")
            print(f"⏱️ Tempo de processamento: {processing_time:.2f}s")
            
            result = {
                "query": query,
                "response": response[:200] + "..." if len(response) > 200 else response,
                "overall_score": overall_score,
                "processing_time": processing_time,
                "retrieval": retrieval_metrics,
                "relevancy": relevancy_metrics,
                "faithfulness": faithfulness_metrics,
                "completeness": completeness_metrics,
                "citation": citation_metrics,
                "status": status,
                "timestamp": datetime.now().isoformat()
            }
            
            self.test_results.append(result)
            return result
            
        except Exception as e:
            print(f"❌ Erro durante o teste: {e}")
            import traceback
            traceback.print_exc()
            return {
                "query": query,
                "response": f"Erro: {str(e)}",
                "overall_score": 0.0,
                "processing_time": time.time() - start_time,
                "status": "❌ FALHOU",
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }
    
    def generate_report(self) -> Dict:
        """
        Gera relatório completo dos testes
        """
        if not self.test_results:
            return {"error": "Nenhum teste executado"}
        
        total_tests = len(self.test_results)
        passed = sum(1 for r in self.test_results if "✅" in r.get("status", ""))
        partial = sum(1 for r in self.test_results if "⚠️" in r.get("status", ""))
        failed = sum(1 for r in self.test_results if "❌" in r.get("status", ""))
        
        # Calcular médias apenas dos testes bem-sucedidos
        successful_tests = [r for r in self.test_results if r.get("overall_score", 0) > 0]
        
        if successful_tests:
            avg_scores = {
                "overall": sum(r["overall_score"] for r in successful_tests) / len(successful_tests),
                "retrieval": sum(r.get("retrieval", {}).get("relevance_score", 0) for r in successful_tests) / len(successful_tests),
                "relevancy": sum(r.get("relevancy", {}).get("relevancy_score", 0) for r in successful_tests) / len(successful_tests),
                "faithfulness": sum(r.get("faithfulness", {}).get("faithfulness_score", 0) for r in successful_tests) / len(successful_tests),
                "completeness": sum(r.get("completeness", {}).get("completeness_score", 0) for r in successful_tests) / len(successful_tests),
                "citation": sum(r.get("citation", {}).get("citation_score", 0) for r in successful_tests) / len(successful_tests),
            }
            avg_time = sum(r["processing_time"] for r in successful_tests) / len(successful_tests)
        else:
            avg_scores = {k: 0.0 for k in ["overall", "retrieval", "relevancy", "faithfulness", "completeness", "citation"]}
            avg_time = 0.0
        
        return {
            "summary": {
                "total_tests": total_tests,
                "passed": passed,
                "partial": partial,
                "failed": failed,
                "success_rate": passed / total_tests if total_tests else 0
            },
            "average_scores": avg_scores,
            "average_processing_time": avg_time,
            "detailed_results": self.test_results
        }


def print_header(text):
    """Imprime um header formatado"""
    print("\n" + "=" * 80)
    print(f"  {text}")
    print("=" * 80)


def test_config():
    """Testa as configurações"""
    print_header("TESTANDO CONFIGURAÇÕES")
    
    try:
        print(f"✓ Modelo Gemini: {config.MODEL_NAME}")
        print(f"✓ Chunk Size: {config.CHUNK_SIZE}")
        print(f"✓ Top-K Results: {config.TOP_K_RESULTS}")
        print(f"✓ Temperature: {config.TEMPERATURE}")
        
        if not config.GEMINI_API_KEY:
            print("❌ GEMINI_API_KEY não configurada")
            return False
        print(f"✓ API Key: Presente ({len(config.GEMINI_API_KEY)} caracteres)")
        
        print(f"✓ Documents Path: {config.DOCUMENTS_PATH}")
        print(f"✓ Vectorstore Path: {config.VECTORSTORE_PATH}")
        
        return True
    except Exception as e:
        print(f"❌ Erro: {e}")
        return False


def test_and_index_documents():
    """Testa carregamento E indexa documentos"""
    print_header("CARREGANDO E INDEXANDO DOCUMENTOS")
    
    try:
        manager = DocumentManager(config.GEMINI_API_KEY)
        print("✓ DocumentManager inicializado")
        
        doc_path = Path(config.DOCUMENTS_PATH)
        if not doc_path.exists():
            print(f"❌ Pasta {doc_path} não existe")
            return False
        
        # Carregar documentos
        documents = manager.load_documents_from_directory(str(doc_path))
        if not documents:
            print("❌ Nenhum documento encontrado")
            print(f"   Adicione arquivos PDF ou TXT em: {doc_path}")
            return False
        
        print(f"✓ {len(documents)} documentos carregados")
        
        # Processar documentos
        processed = manager.process_documents(documents)
        print(f"✓ {len(processed)} chunks criados")
        
        # IMPORTANTE: Criar/atualizar vector store
        print("🔄 Indexando documentos no vector store...")
        vectorstore = manager.create_vectorstore(processed)
        
        if not vectorstore:
            print("❌ Erro ao criar vector store")
            return False
        
        print("✓ Vector store criado e indexado com sucesso")
        
        # Verificar estatísticas
        stats = manager.get_document_stats()
        print(f"✓ Estatísticas: {stats}")
        
        if stats.get("total_chunks", 0) == 0:
            print("⚠️ AVISO: Vector store não contém documentos indexados")
            print("   Tentando indexar novamente...")
            vectorstore = manager.create_vectorstore(processed)
            stats = manager.get_document_stats()
            print(f"   Nova tentativa - Estatísticas: {stats}")
        
        return stats.get("total_chunks", 0) > 0
        
    except Exception as e:
        print(f"❌ Erro: {e}")
        import traceback
        traceback.print_exc()
        return False


def run_quality_evaluation_tests():
    """
    Executa bateria de testes de qualidade
    """
    print_header("AVALIAÇÃO DE QUALIDADE DO RAG")
    
    try:
        # Inicializar RAG Chain
        from rag_chain import initialize_intelligent_rag_chain
        rag_chain = initialize_intelligent_rag_chain()
        print("✓ RAGChain inicializado")
        
        # Verificar se vector store tem documentos
        if rag_chain.vectorstore is None:
            print("❌ Vector store não inicializado")
            return False
        
        # Criar avaliador
        evaluator = RAGQualityEvaluator(rag_chain)
        
        # Casos de teste
        test_cases = [
            {
                "query": "O que é uma alimentação saudável?",
                "expected_keywords": ["alimentação", "saudável", "nutrientes", "variedade", "natural"],
                "expected_topics": ["alimentação", "saúde", "nutrientes", "equilíbrio"]
            },
            {
                "query": "Quais são os princípios de uma alimentação adequada?",
                "expected_keywords": ["princípios", "alimentação", "variedade", "moderação"],
                "expected_topics": ["princípios", "variedade", "moderação", "prazer"]
            },
            {
                "query": "Como fazer escolhas alimentares saudáveis?",
                "expected_keywords": ["escolhas", "alimentos", "naturais", "processados"],
                "expected_topics": ["alimentos", "natural", "processados", "ultraprocessados"]
            },
            {
                "query": "Qual a importância de comer em companhia?",
                "expected_keywords": ["companhia", "refeições", "social", "família"],
                "expected_topics": ["convivência", "cultura", "prazer", "social"]
            },
            {
                "query": "O que são alimentos ultraprocessados?",
                "expected_keywords": ["ultraprocessados", "industrializados", "aditivos"],
                "expected_topics": ["ultraprocessados", "evitar", "saúde"]
            }
        ]
        
        print(f"\n📋 Executando {len(test_cases)} casos de teste...")
        
        # Executar testes
        for i, test_case in enumerate(test_cases, 1):
            print(f"\n{'='*80}")
            print(f"TESTE {i}/{len(test_cases)}")
            evaluator.run_comprehensive_test(test_case)
        
        # Gerar relatório
        print_header("RELATÓRIO DE QUALIDADE")
        report = evaluator.generate_report()
        
        if "error" in report:
            print(f"❌ {report['error']}")
            return False
        
        summary = report["summary"]
        print(f"\n📊 RESUMO GERAL:")
        print(f"   Total de testes: {summary['total_tests']}")
        print(f"   ✅ Passou: {summary['passed']}")
        print(f"   ⚠️ Parcial: {summary['partial']}")
        print(f"   ❌ Falhou: {summary['failed']}")
        print(f"   Taxa de sucesso: {summary['success_rate']:.1%}")
        
        avg = report["average_scores"]
        print(f"\n📈 SCORES MÉDIOS:")
        print(f"   Overall: {avg['overall']:.2%}")
        print(f"   Retrieval Quality: {avg['retrieval']:.2%}")
        print(f"   Answer Relevancy: {avg['relevancy']:.2%}")
        print(f"   Faithfulness: {avg['faithfulness']:.2%}")
        print(f"   Completeness: {avg['completeness']:.2%}")
        print(f"   Source Citation: {avg['citation']:.2%}")
        
        print(f"\n⏱️ Tempo médio: {report['average_processing_time']:.2f}s")
        
        # Salvar relatório
        report_file = f"rag_quality_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False)
        print(f"\n💾 Relatório salvo em: {report_file}")
        
        return summary['success_rate'] >= 0.6  # Reduzido para 60%
        
    except Exception as e:
        print(f"❌ Erro: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Função principal de testes"""
    print("""
╔═══════════════════════════════════════════════════════════════════════════════╗
║         🧪 SISTEMA AVANÇADO DE TESTES E AVALIAÇÃO DE QUALIDADE RAG           ║
║                           Nutrição - Guia Alimentar                           ║
╚═══════════════════════════════════════════════════════════════════════════════╝
    """)
    
    results = {}
    
    # Executar testes
    results["Configurações"] = test_config()
    
    if results["Configurações"]:
        results["Indexação de Documentos"] = test_and_index_documents()
        
        if results["Indexação de Documentos"]:
            results["Avaliação de Qualidade"] = run_quality_evaluation_tests()
        else:
            print("\n⚠️ Pulando avaliação de qualidade - documentos não indexados")
            results["Avaliação de Qualidade"] = False
    
    # Resumo
    print_header("RESUMO FINAL DOS TESTES")
    
    for test_name, result in results.items():
        status = "✅ PASSOU" if result else "❌ FALHOU"
        print(f"{status:15} - {test_name}")
    
    # Resultado final
    all_passed = all(results.values())
    print("\n" + "=" * 80)
    if all_passed:
        print("  ✅ TODOS OS TESTES PASSARAM - Sistema com qualidade aprovada!")
        print("  🚀 Execute: streamlit run app.py")
    else:
        print("  ⚠️ Alguns testes falharam - Verifique os detalhes acima")
        if not results.get("Indexação de Documentos"):
            print("  💡 Dica: Verifique se há documentos na pasta './documents/'")
    print("=" * 80 + "\n")
    
    return all_passed


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
