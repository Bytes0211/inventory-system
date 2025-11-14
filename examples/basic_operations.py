"""
Basic Operations Example
Demonstrates CRUD operations, queries, and basic DynamoDB patterns.
"""
import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from inventory_manager import InventoryManager


def main():
    """Run basic operations examples."""
    
    print("=" * 60)
    print("DynamoDB Inventory System - Basic Operations")
    print("=" * 60)
    
    # Initialize manager
    manager = InventoryManager()
    
    # Example 1: Create a product with variants
    print("\n1. Creating product with variants...")
    product = manager.create_product(
        product_id="LAPTOP-001",
        name="Dell XPS 15",
        category="Electronics",
        base_price=1299.99,
        description="High-performance laptop for professionals",
        variants=[
            {
                "sku": "LAPTOP-001-16GB",
                "ram": "16GB",
                "storage": "512GB SSD",
                "price": 1299.99,
                "stock": 50,
                "warehouse": "WEST"
            },
            {
                "sku": "LAPTOP-001-32GB",
                "ram": "32GB",
                "storage": "1TB SSD",
                "price": 1599.99,
                "stock": 30,
                "warehouse": "WEST"
            }
        ]
    )
    print(f"✓ Created product: {product['Name']}")
    
    # Example 2: Get product with variants
    print("\n2. Retrieving product with variants...")
    result = manager.get_product_with_variants("LAPTOP-001")
    print(f"✓ Product: {result['product']['Name']}")
    print(f"  Variants: {len(result['variants'])}")
    for variant in result['variants']:
        print(f"    - {variant['SKU']}: ${variant['Price']} (Stock: {variant['Stock']})")
    
    # Example 3: Create more products
    print("\n3. Creating additional products...")
    manager.create_product(
        product_id="MOUSE-001",
        name="Logitech MX Master 3",
        category="Electronics",
        base_price=99.99,
        variants=[
            {"sku": "MOUSE-001-BLACK", "color": "Black", "price": 99.99, "stock": 100, "warehouse": "EAST"}
        ]
    )
    
    manager.create_product(
        product_id="DESK-001",
        name="Standing Desk Pro",
        category="Furniture",
        base_price=599.99,
        variants=[
            {"sku": "DESK-001-WHITE", "color": "White", "price": 599.99, "stock": 15, "warehouse": "WEST"}
        ]
    )
    print("✓ Created MOUSE-001 and DESK-001")
    
    # Example 4: Query products by category
    print("\n4. Querying products by category...")
    electronics = manager.get_products_by_category("Electronics")
    print(f"✓ Found {len(electronics)} electronics products:")
    for product in electronics:
        print(f"  - {product['Name']}: ${product['BasePrice']}")
    
    # Example 5: Query products by category with price filter
    print("\n5. Querying electronics under $200...")
    affordable = manager.get_products_by_category("Electronics", max_price=200)
    print(f"✓ Found {len(affordable)} affordable electronics")
    
    # Example 6: Update stock
    print("\n6. Updating stock...")
    try:
        updated = manager.update_stock(
            sku="LAPTOP-001-16GB",
            product_id="LAPTOP-001",
            quantity_change=-5,
            min_stock=5  # Ensure we don't go below 5
        )
        print(f"✓ Updated stock for LAPTOP-001-16GB: {updated['Stock']}")
    except Exception as e:
        print(f"✗ Stock update failed: {e}")
    
    # Example 7: Create an order
    print("\n7. Creating an order...")
    order = manager.create_order_transaction(
        order_id="ORD-2025-001",
        customer_id="CUST-12345",
        items=[
            {"sku": "LAPTOP-001-16GB", "quantity": 1, "price": 1299.99},
            {"sku": "MOUSE-001-BLACK", "quantity": 2, "price": 99.99}
        ]
    )
    print(f"✓ Created order: {order['OrderId']}")
    print(f"  Total: ${order['Total']}")
    print(f"  Status: {order['Status']}")
    
    # Example 8: Get order with items
    print("\n8. Retrieving order with items...")
    order_result = manager.get_order_with_items("ORD-2025-001")
    print(f"✓ Order: {order_result['order']['OrderId']}")
    print(f"  Items: {len(order_result['items'])}")
    for item in order_result['items']:
        print(f"    - {item['SKU']}: Qty {item['Quantity']} @ ${item['Price']}")
    
    # Example 9: Get customer orders
    print("\n9. Getting customer orders...")
    customer_orders = manager.get_customer_orders("CUST-12345")
    print(f"✓ Found {len(customer_orders)} orders for customer")
    
    # Example 10: Batch create products
    print("\n10. Batch creating products...")
    batch_products = [
        {"product_id": f"PROD-{i:03d}", "name": f"Product {i}", "category": "Test", "price": 10.99 + i}
        for i in range(1, 6)
    ]
    result = manager.batch_create_products(batch_products)
    print(f"✓ Batch created {result['count']} products")
    
    # Example 11: Get low stock items
    print("\n11. Checking low stock items...")
    low_stock = manager.get_low_stock_items(warehouse="WEST", threshold=20)
    print(f"✓ Found {len(low_stock)} low stock items:")
    for item in low_stock:
        print(f"  - {item['SKU']}: {item['Stock']} units")
    
    print("\n" + "=" * 60)
    print("✓ All basic operations completed successfully!")
    print("=" * 60)


if __name__ == '__main__':
    try:
        # Load environment variables
        from dotenv import load_dotenv
        load_dotenv()
    except ImportError:
        pass
    
    main()
