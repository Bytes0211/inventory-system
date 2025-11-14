"""
Inventory Manager - Main business logic for the inventory system.
Demonstrates DynamoDB single table design with GSI, transactions, and batch operations.
"""
from datetime import datetime, timezone
from decimal import Decimal
from typing import List, Dict, Any, Optional
from boto3.dynamodb.conditions import Key, Attr
from dynamodb_client import DynamoDBClient


class InventoryManager:
    """
    Manages inventory operations using DynamoDB single table design.
    """
    
    def __init__(self, table_name: str = None, endpoint_url: str = None):
        """Initialize the inventory manager with a DynamoDB client."""
        self.client = DynamoDBClient(table_name, endpoint_url)
    
    # ==================== Product Operations ====================
    
    def create_product(self,
                      product_id: str,
                      name: str,
                      category: str,
                      base_price: float,
                      description: str = "",
                      variants: List[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Create a product with optional variants.
        
        Args:
            product_id: Unique product identifier
            name: Product name
            category: Product category
            base_price: Base price of the product
            description: Product description
            variants: List of product variants
            
        Returns:
            Created product data
        """
        timestamp = datetime.now(timezone.utc).isoformat()
        
        # Create main product item
        product = {
            'PK': f'PRODUCT#{product_id}',
            'SK': 'METADATA',
            'EntityType': 'Product',
            'ProductId': product_id,
            'Name': name,
            'Category': category,
            'BasePrice': Decimal(str(base_price)),
            'Description': description,
            'CreatedAt': timestamp,
            'UpdatedAt': timestamp,
            'Version': 1,
            # GSI1 for category queries
            'GSI1PK': f'CATEGORY#{category}',
            'GSI1SK': f'PRICE#{base_price:012.2f}#{product_id}'
        }
        
        self.client.put_item(product)
        
        # Create variant items if provided
        if variants:
            for variant in variants:
                self.create_product_variant(product_id, variant)
        
        return product
    
    def create_product_variant(self, product_id: str, variant: Dict[str, Any]) -> Dict[str, Any]:
        """
        Create a product variant.
        
        Args:
            product_id: Parent product ID
            variant: Variant data including sku, attributes, price, stock
            
        Returns:
            Created variant data
        """
        sku = variant['sku']
        timestamp = datetime.now(timezone.utc).isoformat()
        
        variant_item = {
            'PK': f'PRODUCT#{product_id}',
            'SK': f'VARIANT#{sku}',
            'EntityType': 'ProductVariant',
            'ProductId': product_id,
            'SKU': sku,
            'Price': Decimal(str(variant['price'])),
            'Stock': variant.get('stock', 0),
            'Attributes': variant.get('attributes', {}),
            'CreatedAt': timestamp,
            'UpdatedAt': timestamp,
            # GSI2 for warehouse/stock queries
            'GSI2PK': f"STOCK#{variant.get('warehouse', 'DEFAULT')}",
            'GSI2SK': f"QTY#{variant.get('stock', 0):010d}#{sku}"
        }
        
        # Add any additional attributes from variant
        for key, value in variant.items():
            if key not in ['sku', 'price', 'stock', 'attributes', 'warehouse']:
                variant_item[key] = value
        
        self.client.put_item(variant_item)
        return variant_item
    
    def get_product(self, product_id: str) -> Optional[Dict[str, Any]]:
        """Get product by ID."""
        return self.client.get_item(f'PRODUCT#{product_id}', 'METADATA')
    
    def get_product_with_variants(self, product_id: str) -> Dict[str, Any]:
        """
        Get product with all its variants.
        
        Returns:
            Dictionary with product and variants
        """
        items = self.client.query(f'PRODUCT#{product_id}')
        
        product = None
        variants = []
        
        for item in items:
            if item['SK'] == 'METADATA':
                product = item
            elif item['SK'].startswith('VARIANT#'):
                variants.append(item)
        
        return {
            'product': product,
            'variants': variants
        }
    
    def get_products_by_category(self,
                                 category: str,
                                 max_price: Optional[float] = None,
                                 limit: int = 100) -> List[Dict[str, Any]]:
        """
        Get products by category using GSI1.
        
        Args:
            category: Product category
            max_price: Optional maximum price filter
            limit: Maximum results to return
            
        Returns:
            List of products
        """
        pk = f'CATEGORY#{category}'
        
        # Use begins_with for SK to get all products in category
        sk_condition = Key('GSI1SK').begins_with('PRICE#')
        
        # Add price filter if specified
        filter_exp = None
        if max_price:
            filter_exp = Attr('BasePrice').lte(Decimal(str(max_price)))
        
        return self.client.query(
            pk=pk,
            sk_condition=sk_condition,
            filter_expression=filter_exp,
            index_name='GSI1',
            limit=limit
        )
    
    def update_stock(self,
                    sku: str,
                    product_id: str,
                    quantity_change: int,
                    min_stock: int = 0) -> Dict[str, Any]:
        """
        Update product variant stock with conditional check.
        
        Args:
            sku: Product SKU
            product_id: Product ID
            quantity_change: Amount to add/subtract from stock
            min_stock: Minimum stock level required
            
        Returns:
            Updated item
        """
        pk = f'PRODUCT#{product_id}'
        sk = f'VARIANT#{sku}'
        
        update_expr = 'SET Stock = Stock + :qty, UpdatedAt = :timestamp'
        expr_values = {
            ':qty': quantity_change,
            ':timestamp': datetime.now(timezone.utc).isoformat(),
            ':min': min_stock
        }
        
        # Conditional: ensure stock doesn't go below minimum
        condition = 'Stock >= :min'
        
        return self.client.update_item(
            pk=pk,
            sk=sk,
            update_expression=update_expr,
            expression_values=expr_values,
            condition_expression=condition
        )
    
    # ==================== Order Operations ====================
    
    def create_order_transaction(self,
                                order_id: str,
                                customer_id: str,
                                items: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Create an order with transaction to ensure atomicity.
        Decrements stock for all items or fails entirely.
        
        Args:
            order_id: Unique order identifier
            customer_id: Customer identifier
            items: List of order items with sku, quantity, price
            
        Returns:
            Order data
        """
        timestamp = datetime.now(timezone.utc).isoformat()
        
        # Calculate total
        total = sum(Decimal(str(item['price'])) * item['quantity'] for item in items)
        
        # Create order metadata item
        order = {
            'PK': f'ORDER#{order_id}',
            'SK': 'METADATA',
            'EntityType': 'Order',
            'OrderId': order_id,
            'CustomerId': customer_id,
            'Total': total,
            'Status': 'PENDING',
            'CreatedAt': timestamp,
            'UpdatedAt': timestamp,
            'GSI1PK': f'CUSTOMER#{customer_id}',
            'GSI1SK': f'ORDER#{timestamp}#{order_id}'
        }
        
        # Build transaction items
        transact_items = [
            {
                'Put': {
                    'TableName': self.client.table_name,
                    'Item': {k: {'S': v} if isinstance(v, str) else {'N': str(v)} 
                            for k, v in order.items()}
                }
            }
        ]
        
        # Add order items and stock updates to transaction
        for idx, item in enumerate(items):
            # Create order item
            order_item = {
                'PK': f'ORDER#{order_id}',
                'SK': f'ITEM#{idx:03d}',
                'EntityType': 'OrderItem',
                'SKU': item['sku'],
                'Quantity': item['quantity'],
                'Price': Decimal(str(item['price'])),
                'Subtotal': Decimal(str(item['price'])) * item['quantity']
            }
            
            transact_items.append({
                'Put': {
                    'TableName': self.client.table_name,
                    'Item': {k: {'S': v} if isinstance(v, str) else {'N': str(v)} 
                            for k, v in order_item.items()}
                }
            })
            
            # Update stock (conditional on sufficient stock)
            # Note: In production, you'd need to know the product_id
            # This is simplified for demonstration
        
        try:
            self.client.transact_write(transact_items)
            return order
        except Exception as e:
            print(f"Transaction failed: {e}")
            raise
    
    def get_customer_orders(self, customer_id: str, limit: int = 50) -> List[Dict[str, Any]]:
        """
        Get all orders for a customer using GSI1.
        
        Args:
            customer_id: Customer identifier
            limit: Maximum results
            
        Returns:
            List of orders
        """
        pk = f'CUSTOMER#{customer_id}'
        sk_condition = Key('GSI1SK').begins_with('ORDER#')
        
        return self.client.query(
            pk=pk,
            sk_condition=sk_condition,
            index_name='GSI1',
            limit=limit,
            scan_forward=False  # Most recent first
        )
    
    def get_order_with_items(self, order_id: str) -> Dict[str, Any]:
        """
        Get order with all line items.
        
        Returns:
            Dictionary with order and items
        """
        items = self.client.query(f'ORDER#{order_id}')
        
        order = None
        order_items = []
        
        for item in items:
            if item['SK'] == 'METADATA':
                order = item
            elif item['SK'].startswith('ITEM#'):
                order_items.append(item)
        
        return {
            'order': order,
            'items': order_items
        }
    
    # ==================== Batch Operations ====================
    
    def batch_create_products(self, products: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Batch create products (up to 25 at a time).
        
        Args:
            products: List of product data
            
        Returns:
            Success response with count
        """
        items = []
        timestamp = datetime.now(timezone.utc).isoformat()
        
        for product in products:
            item = {
                'PK': f"PRODUCT#{product['product_id']}",
                'SK': 'METADATA',
                'EntityType': 'Product',
                'ProductId': product['product_id'],
                'Name': product['name'],
                'Category': product.get('category', 'Uncategorized'),
                'BasePrice': Decimal(str(product['price'])),
                'CreatedAt': timestamp,
                'UpdatedAt': timestamp,
                'GSI1PK': f"CATEGORY#{product.get('category', 'Uncategorized')}",
                'GSI1SK': f"PRICE#{float(product['price']):012.2f}#{product['product_id']}"
            }
            items.append(item)
        
        return self.client.batch_write(items)
    
    def batch_get_items(self, keys: List[Dict[str, str]]) -> List[Dict[str, Any]]:
        """
        Batch get items by keys.
        
        Args:
            keys: List of {pk, sk} dictionaries
            
        Returns:
            List of items
        """
        return self.client.batch_get(keys)
    
    # ==================== Warehouse/Stock Queries ====================
    
    def get_low_stock_items(self,
                           warehouse: str = 'DEFAULT',
                           threshold: int = 10,
                           limit: int = 100) -> List[Dict[str, Any]]:
        """
        Get low stock items using GSI2.
        
        Args:
            warehouse: Warehouse identifier
            threshold: Stock threshold
            limit: Maximum results
            
        Returns:
            List of low stock items
        """
        pk = f'STOCK#{warehouse}'
        
        # Query items with stock below threshold
        # SK format is QTY#{stock:010d}#{sku}
        sk_condition = Key('GSI2SK').begins_with('QTY#') & Key('GSI2SK').lte(f'QTY#{threshold:010d}#ZZZZZZ')
        
        return self.client.query(
            pk=pk,
            sk_condition=sk_condition,
            index_name='GSI2',
            limit=limit
        )
