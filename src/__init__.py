"""DynamoDB Inventory System - Core Module"""
from .dynamodb_client import DynamoDBClient
from .inventory_manager import InventoryManager

__all__ = ['DynamoDBClient', 'InventoryManager']
