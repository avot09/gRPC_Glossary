import sys
import os

current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, current_dir)

import grpc
from concurrent import futures
import logging
from sqlalchemy.orm import Session
from sqlalchemy import func

try:
    from generated import glossary_pb2, glossary_pb2_grpc
    from database import get_db, init_db
    from models import Term
except ImportError as e:
    print(f"Import error: {e}")
    print(f"Current directory: {current_dir}")
    print(f"sys.path: {sys.path}")
    raise

class GlossaryServicer(glossary_pb2_grpc.GlossaryServiceServicer):
    """Реализация gRPC сервиса"""
    
    def __init__(self):
        init_db()
        logging.info("База данных инициализирована")
    
    def _get_db(self) -> Session:
        """Получение сессии БД"""
        return next(get_db())
    
    def _term_to_proto(self, term):
        """Конвертация SQLAlchemy модели в protobuf"""
        if not term:
            return None
        
        return glossary_pb2.Term(
            id=term.id,
            term=term.term,
            description=term.description,
            category=term.category,
            created_at=term.created_at.isoformat() if term.created_at else "",
            updated_at=term.updated_at.isoformat() if term.updated_at else ""
        )
    
    def CreateTerm(self, request, context):
        """Создание нового термина"""
        db = self._get_db()
        
        existing = db.query(Term).filter(
            func.lower(Term.term) == request.term.lower()
        ).first()
        
        if existing:
            context.set_code(grpc.StatusCode.ALREADY_EXISTS)
            context.set_details(f"Термин '{request.term}' уже существует")
            return glossary_pb2.Term()
        
        db_term = Term(
            term=request.term,
            description=request.description,
            category=request.category if request.category else "Общий"
        )
        
        db.add(db_term)
        db.commit()
        db.refresh(db_term)
        
        logging.info(f"Создан новый термин: {request.term}")
        return self._term_to_proto(db_term)
    
    def GetTerm(self, request, context):
        """Получение термина по ID"""
        db = self._get_db()
        term = db.query(Term).filter(Term.id == request.term_id).first()
        
        if not term:
            context.set_code(grpc.StatusCode.NOT_FOUND)
            context.set_details(f"Термин с ID {request.term_id} не найден")
            return glossary_pb2.Term()
        
        return self._term_to_proto(term)
    
    def ListTerms(self, request, context):
        """Получение списка терминов с пагинацией"""
        db = self._get_db()
        
        query = db.query(Term)
        
        if request.category:
            query = query.filter(Term.category == request.category)
        
        total_count = query.count()
        
        terms = query.offset(request.skip).limit(request.limit).all()
        
        response = glossary_pb2.ListTermsResponse(
            terms=[self._term_to_proto(t) for t in terms],
            total_count=total_count
        )
        return response
    
    def UpdateTerm(self, request, context):
        """Обновление существующего термина"""
        db = self._get_db()
        
        db_term = db.query(Term).filter(Term.id == request.term_id).first()
        
        if not db_term:
            context.set_code(grpc.StatusCode.NOT_FOUND)
            context.set_details(f"Термин с ID {request.term_id} не найден")
            return glossary_pb2.Term()
        
        if request.term:
            existing = db.query(Term).filter(
                Term.id != request.term_id,
                func.lower(Term.term) == request.term.lower()
            ).first()
            if existing:
                context.set_code(grpc.StatusCode.ALREADY_EXISTS)
                context.set_details(f"Термин '{request.term}' уже существует")
                return glossary_pb2.Term()
            db_term.term = request.term
        
        if request.description:
            db_term.description = request.description
        
        if request.category:
            db_term.category = request.category
        
        db.commit()
        db.refresh(db_term)
        
        logging.info(f"Обновлен термин с ID {request.term_id}")
        return self._term_to_proto(db_term)
    
    def DeleteTerm(self, request, context):
        """Удаление термина"""
        db = self._get_db()
        
        db_term = db.query(Term).filter(Term.id == request.term_id).first()
        
        if not db_term:
            context.set_code(grpc.StatusCode.NOT_FOUND)
            context.set_details(f"Термин с ID {request.term_id} не найден")
            return glossary_pb2.DeleteResponse(success=False, message="Термин не найден")
        
        db.delete(db_term)
        db.commit()
        
        logging.info(f"Удален термин с ID {request.term_id}")
        return glossary_pb2.DeleteResponse(
            success=True,
            message=f"Термин с ID {request.term_id} успешно удален"
        )
    
    def SearchTerms(self, request, context):
        """Поиск терминов по названию или описанию"""
        db = self._get_db()
        
        search_pattern = f"%{request.keyword}%"
        terms = db.query(Term).filter(
            (Term.term.ilike(search_pattern)) |
            (Term.description.ilike(search_pattern))
        ).all()
        
        response = glossary_pb2.ListTermsResponse(
            terms=[self._term_to_proto(t) for t in terms],
            total_count=len(terms)
        )
        return response
    
    def GetCategories(self, request, context):
        """Получение списка всех категорий"""
        db = self._get_db()
        
        categories = db.query(Term.category).distinct().all()
        category_list = [cat[0] for cat in categories if cat[0]]
        
        return glossary_pb2.CategoriesResponse(categories=category_list)

def serve():
    """Запуск gRPC сервера"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    logger = logging.getLogger(__name__)
    
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    
    glossary_pb2_grpc.add_GlossaryServiceServicer_to_server(
        GlossaryServicer(), server
    )
    
    port = 50051
    server.add_insecure_port(f'[::]:{port}')
    
    server.start()
    logger.info(f" gRPC сервер запущен на порту {port}")
    logger.info("=" * 50)
    logger.info("Доступные методы:")
    logger.info("1. CreateTerm - создание термина")
    logger.info("2. GetTerm - получение термина по ID")
    logger.info("3. ListTerms - список с пагинацией и фильтрацией")
    logger.info("4. UpdateTerm - обновление термина")
    logger.info("5. DeleteTerm - удаление термина")
    logger.info("6. SearchTerms - поиск по ключевому слову")
    logger.info("7. GetCategories - список категорий")
    logger.info("=" * 50)
    logger.info("\nДля тестирования запустите в другом терминале:")
    logger.info("python src/client.py")
    logger.info("=" * 50)
    
    try:
        server.wait_for_termination()
    except KeyboardInterrupt:
        logger.info("Остановка сервера...")
        server.stop(0)

if __name__ == '__main__':
    serve()