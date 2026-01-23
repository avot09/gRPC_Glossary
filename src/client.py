import sys
import os

# Добавляем текущую директорию в Python path
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, current_dir)

import grpc

try:
    from generated import glossary_pb2, glossary_pb2_grpc
except ImportError as e:
    print(f"Import error: {e}")
    print(f"Убедитесь что вы сгенерировали protobuf код:")
    print(f"python -m grpc_tools.protoc -I=src/protos --python_out=src/generated --pyi_out=src/generated --grpc_python_out=src/generated src/protos/glossary.proto")
    print(f"И исправили импорт в glossary_pb2_grpc.py")
    raise

def run_tests():
    """Запуск тестов всех операций БЕЗ изменения базы данных"""
    print("=" * 60)
    print("ТЕСТИРОВАНИЕ gRPC GLOSSARY API (ТОЛЬКО ЧТЕНИЕ)")
    print("=" * 60)
    
    # Подключаемся к серверу
    print("Подключение к серверу localhost:50051...")
    try:
        channel = grpc.insecure_channel('localhost:50051')
        stub = glossary_pb2_grpc.GlossaryServiceStub(channel)
        
        # Тест 1: Проверка соединения через GetCategories
        print("\n1. Проверка соединения...")
        try:
            categories = stub.GetCategories(glossary_pb2.Empty())
            print(f"   Сервер доступен")
            print(f"   Категорий в базе: {len(categories.categories)}")
        except grpc.RpcError as e:
            print(f"   Сервер недоступен: {e.details()}")
            print(f"\nУбедитесь что сервер запущен:")
            print(f"   python src/server.py")
            return
        
        # Тест 2: Получение списка всех терминов (БЕЗ создания новых!)
        print("\n2. Получение списка терминов (пагинация):")
        list_response = stub.ListTerms(glossary_pb2.ListTermsRequest(
            skip=0,
            limit=5  # Показываем только первые 5
        ))
        print(f"   Всего терминов в базе: {list_response.total_count}")
        
        if list_response.total_count == 0:
            print("   База данных пуста")
        else:
            print(f"   Первые {min(5, list_response.total_count)} терминов:")
            for i, term in enumerate(list_response.terms[:5], 1):
                print(f"   {i}. {term.term} [{term.category}]")
        
        # Тест 3: Получение конкретного термина (если есть в базе)
        print("\n3. Получение конкретного термина:")
        if list_response.total_count > 0:
            # Берем первый существующий ID
            first_term = list_response.terms[0]
            try:
                term_response = stub.GetTerm(glossary_pb2.GetTermRequest(
                    term_id=first_term.id
                ))
                print(f"   Найден термин:")
                print(f"      Название: {term_response.term}")
                print(f"      Описание: {term_response.description[:60]}...")
                print(f"      Категория: {term_response.category}")
            except grpc.RpcError as e:
                print(f"   Не удалось получить термин: {e.details()}")
        else:
            print("   Нет терминов для получения")
        
        # Тест 4: Поиск по ключевому слову (на примере безопасности)
        print("\n4. Поиск по ключевому слову 'security':")
        try:
            search_response = stub.SearchTerms(glossary_pb2.SearchTermsRequest(
                keyword="security"
            ))
            print(f"   Найдено терминов: {search_response.total_count}")
            if search_response.terms:
                for term in search_response.terms[:3]:  # Показываем максимум 3
                    print(f"   * {term.term}: {term.description[:50]}...")
            else:
                print("   Ничего не найдено")
        except grpc.RpcError as e:
            print(f"   Ошибка поиска: {e.details()}")
        
        # Тест 5: Фильтрация по категории
        print("\n5. Фильтрация по категории:")
        if list_response.total_count > 0:
            # Берем первую категорию из существующих терминов
            first_category = list_response.terms[0].category
            try:
                filtered_response = stub.ListTerms(glossary_pb2.ListTermsRequest(
                    skip=0,
                    limit=10,
                    category=first_category
                ))
                print(f"   Категория '{first_category}': {filtered_response.total_count} терминов")
            except grpc.RpcError as e:
                print(f"   Ошибка фильтрации: {e.details()}")
        else:
            print("   Нет категорий для фильтрации")
        
        # Тест 6: Получение всех категорий (повторно, для полноты)
        print("\n6. Список всех категорий:")
        categories = stub.GetCategories(glossary_pb2.Empty())
        if categories.categories:
            print("   Категории:", ", ".join(categories.categories))
        else:
            print("   Категорий пока нет")
        
        # Тест 7: Проверка несуществующего термина
        print("\n7. Проверка обработки ошибок:")
        try:
            # Пробуем получить несуществующий ID (например, 999)
            stub.GetTerm(glossary_pb2.GetTermRequest(term_id=999))
            print("   Ожидалась ошибка 'не найден', но ее не было")
        except grpc.RpcError as e:
            if e.code() == grpc.StatusCode.NOT_FOUND:
                print(f"   Корректная обработка ошибки: {e.details()}")
            else:
                print(f"   Неожиданная ошибка: {e.details()}")
        
        print("\n" + "=" * 60)
        print("ТЕСТИРОВАНИЕ ЗАВЕРШЕНО БЕЗ ИЗМЕНЕНИЯ БАЗЫ!")
        print("=" * 60)
        print("\nСтатистика базы данных:")
        print(f"   * Всего терминов: {list_response.total_count}")
        print(f"   * Категорий: {len(categories.categories)}")
        print(f"   * Сервер: localhost:50051")
        
    except grpc.RpcError as e:
        print(f"\nОШИБКА gRPC: {e.code().name}")
        print(f"   Детали: {e.details()}")
        print("\nУбедитесь что сервер запущен!")
        print("   Запустите в другом терминале: python src/server.py")
    except Exception as e:
        print(f"\nНЕИЗВЕСТНАЯ ОШИБКА: {e}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    run_tests()