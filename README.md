# DynamoDB Inventory Management System

An AWS DynamoDB project demonstrating advanced features including Global Secondary Indexes (GSI), Local Secondary Indexes (LSI), DynamoDB Streams, Transactions, Batch Operations, and Query Optimization.

## 🎯 Project Overview

This project implements a complete inventory management system using DynamoDB, showcasing real-world patterns and best practices for designing scalable NoSQL applications.

## ✨ Key Features

### Core DynamoDB Concepts
- **Single Table Design** - Multiple entity types in one table
- **Composite Keys** - Partition key and sort key patterns
- **Global Secondary Indexes (GSI)** - Query by different attributes
- **Local Secondary Indexes (LSI)** - Alternative sort orders
- **DynamoDB Streams** - Change data capture and event processing
- **Transactions** - ACID operations across multiple items
- **Batch Operations** - Efficient bulk reads and writes
- **Conditional Writes** - Optimistic locking and data integrity
- **TTL (Time To Live)** - Automatic item expiration
- **Query Optimization** - Efficient access patterns

### Application Features
- Product inventory tracking with variants
- Order management with multiple items
- Warehouse location tracking
- Low stock alerts via DynamoDB Streams
- Audit logging for all changes
- Batch import/export functionality
- Transaction-based order fulfillment

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────┐
│                  DynamoDB Table                         │
│                 InventorySystem                         │
│                                                         │
│  PK: PRODUCT#{id} / ORDER#{id} / WAREHOUSE#{id}        │
│  SK: METADATA / VARIANT#{id} / ITEM#{id}               │
│                                                         │
│  GSI1: byCategory-byPrice                              │
│  GSI2: byWarehouse-byStock                             │
│  LSI1: byCreatedDate                                   │
│                                                         │
│  Streams: InventoryChangeStream                        │
└─────────────────────────────────────────────────────────┘
         │                    │
         ▼                    ▼
   Stream Processor    Application Layer
   (Low Stock Alerts)  (CRUD + Queries)
```

## 🚀 Getting Started

### Prerequisites
- Python 3.9+
- AWS Account
- AWS CLI configured
- boto3 library

### Installation

```bash
# Clone the repository
git clone <repository-url>
cd dynamodb-inventory-system

# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### Configuration

Create a `.env` file:
```bash
AWS_REGION=us-east-1
DYNAMODB_TABLE_NAME=InventorySystem
DYNAMODB_ENDPOINT_URL=  # Leave empty for AWS, set for local
```

### Running Locally with DynamoDB Local

```bash
# Start DynamoDB Local (Docker)
docker run -p 8000:8000 amazon/dynamodb-local

# Set local endpoint
export DYNAMODB_ENDPOINT_URL=http://localhost:8000

# Initialize the table
python scripts/setup_table.py

# Run example operations
python examples/basic_operations.py
```

## 📚 Usage Examples

### Product Management

```python
from inventory_system import InventoryManager

manager = InventoryManager()

# Create a product with variants
product = manager.create_product(
    product_id="LAPTOP-001",
    name="Dell XPS 15",
    category="Electronics",
    base_price=1299.99,
    variants=[
        {"sku": "LAPTOP-001-16GB", "ram": "16GB", "price": 1299.99, "stock": 50},
        {"sku": "LAPTOP-001-32GB", "ram": "32GB", "price": 1599.99, "stock": 30}
    ]
)

# Query products by category
electronics = manager.get_products_by_category("Electronics", max_price=2000)

# Update stock with conditional write
manager.update_stock(
    sku="LAPTOP-001-16GB",
    quantity=-5,
    condition="stock >= 5"  # Only if enough stock
)
```

### Order Management

```python
# Create an order with transaction
order = manager.create_order_transaction(
    order_id="ORD-12345",
    customer_id="CUST-789",
    items=[
        {"sku": "LAPTOP-001-16GB", "quantity": 2, "price": 1299.99},
        {"sku": "MOUSE-001", "quantity": 1, "price": 49.99}
    ]
)

# Query orders by customer
customer_orders = manager.get_customer_orders("CUST-789")
```

### Batch Operations

```python
# Batch import products
products = [
    {"product_id": "PROD-001", "name": "Product 1", "price": 10.99},
    {"product_id": "PROD-002", "name": "Product 2", "price": 20.99},
    # ... up to 25 items
]
manager.batch_create_products(products)

# Batch get items
items = manager.batch_get_items([
    {"pk": "PRODUCT#LAPTOP-001", "sk": "METADATA"},
    {"pk": "ORDER#ORD-12345", "sk": "METADATA"}
])
```

### Stream Processing

```python
from stream_processor import LowStockAlertProcessor

# Process DynamoDB Stream events
processor = LowStockAlertProcessor()
processor.process_stream_records(stream_records)
```

## 🗂️ Project Structure

```
dynamodb-inventory-system/
├── README.md
├── requirements.txt
├── .env.example
├── .gitignore
│
├── src/
│   ├── __init__.py
│   ├── inventory_manager.py      # Main business logic
│   ├── dynamodb_client.py        # DynamoDB wrapper
│   ├── models.py                 # Data models
│   ├── query_patterns.py         # Access patterns
│   └── stream_processor.py       # Stream event handler
│
├── scripts/
│   ├── setup_table.py            # Table creation with indexes
│   ├── seed_data.py              # Sample data generator
│   └── migrate_data.py           # Data migration utilities
│
├── examples/
│   ├── basic_operations.py       # CRUD examples
│   ├── advanced_queries.py       # GSI/LSI query examples
│   ├── transactions.py           # Transaction examples
│   └── batch_operations.py       # Batch operation examples
│
├── tests/
│   ├── __init__.py
│   ├── test_inventory_manager.py
│   ├── test_query_patterns.py
│   ├── test_transactions.py
│   └── test_stream_processor.py
│
└── docs/
    ├── TABLE_DESIGN.md           # Single table design explanation
    ├── ACCESS_PATTERNS.md        # Query patterns documentation
    └── BEST_PRACTICES.md         # DynamoDB best practices
```

## 🔍 Access Patterns

The table is designed to support these common access patterns:

1. **Get product by ID** - Direct key lookup
2. **Get all variants of a product** - Query on PK
3. **List products by category** - GSI1 query
4. **Find products in price range** - GSI1 query with filter
5. **Get warehouse inventory** - GSI2 query
6. **Find low stock items** - GSI2 query with condition
7. **Get all orders for a customer** - Query with begins_with
8. **Get recent orders** - LSI1 query
9. **Get order details with items** - Query on PK

## 🧪 Testing

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src --cov-report=html

# Run specific test file
pytest tests/test_inventory_manager.py -v

# Test against local DynamoDB
DYNAMODB_ENDPOINT_URL=http://localhost:8000 pytest
```

## 📊 Performance Considerations

- **Read Capacity**: GSI queries consume RCUs from the index
- **Write Capacity**: GSI updates consume additional WCUs
- **Batch Operations**: More efficient than individual operations
- **Transactions**: Up to 25 items per transaction
- **Query vs Scan**: Always prefer Query over Scan when possible
- **Projection**: Use sparse indexes and projections to reduce costs

## 🎓 Learning Objectives

This project teaches:
- Single table design patterns
- Efficient use of partition and sort keys
- When to use GSI vs LSI
- Transaction guarantees and limitations
- Stream processing for event-driven architectures
- Batch operations for performance
- Conditional expressions for data integrity
- Cost optimization strategies

## 🚧 Advanced Topics Covered

1. **Composite Key Strategies** - Hierarchical data modeling
2. **Overloading GSI Keys** - Multiple entity types in one index
3. **Sparse Indexes** - Conditional index entries
4. **Write Sharding** - Distributing hot partition keys
5. **Optimistic Locking** - Version numbers and timestamps
6. **Time Series Data** - TTL for automatic cleanup
7. **Event Sourcing** - Using streams for audit logs

## 📖 Additional Resources

- [DynamoDB Best Practices](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/best-practices.html)
- [Single Table Design](https://www.alexdebrie.com/posts/dynamodb-single-table/)
- [The DynamoDB Book](https://www.dynamodbbook.com/)

## 🤝 Contributing

Contributions welcome! Please read the contributing guidelines first.

## 📝 License

MIT License - See LICENSE file for details

---

**Note**: This is an educational project demonstrating intermediate to advanced DynamoDB concepts. For production use, consider additional security, monitoring, and error handling.
