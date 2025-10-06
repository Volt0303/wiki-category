"""
Custom exceptions for the history chatbot application
"""


class ChatbotError(Exception):
    """Base exception for chatbot errors"""
    pass


class ConfigurationError(ChatbotError):
    """Configuration related errors"""
    pass


class DatabaseError(ChatbotError):
    """Database connection and query errors"""
    pass


class EmbeddingError(ChatbotError):
    """Embedding generation errors"""
    pass


class QueryEnhancementError(ChatbotError):
    """Query enhancement errors"""
    pass


class RAGError(ChatbotError):
    """RAG answer generation errors"""
    pass


class TemplateError(ChatbotError):
    """Template loading and processing errors"""
    pass
