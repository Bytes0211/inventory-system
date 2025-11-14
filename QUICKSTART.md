# Quick Start Guide

Get up and running with the DynamoDB Inventory System in 5 minutes!

## Prerequisites

- Python 3.9+
- Docker (for local DynamoDB)
- AWS Account (optional, for AWS deployment)

## Option 1: Local Development (Recommended for Learning)

### Step 1: Start DynamoDB Local

```bash
docker run -d -p 8000:8000 --name dynamodb-local amazon/dynamodb-local
```

### Step 2: Setup Project

```bash
# Clone or navigate to project directory
cd dynamodb-inventory-system

# Create and activate virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### Step 3: Configure Environment

```bash
# Copy environment template
cp .env.example .env

# Edit .env to use local endpoint
export DYNAMODB_ENDPOINT_URL=http://localhost:8000
```

### Step 4: Create Table

```bash
python scripts/setup_table.py
```

You should see:
```
✓ Creating table 'InventorySystem'...
✓ Table ARN: arn:aws:dynamodb:...
Waiting for table to become active...
✓ Table 'InventorySystem' is now active!
```

### Step 5: Run Examples

```bash
python examples/basic_operations.py
```

This will:
- Create products with variants
- Query products by category
- Update stock levels
- Create orders
- Batch operations
- And more!

## Option 2: AWS Deployment

### Step 1: Configure AWS Credentials

```bash
aws configure
# Enter your AWS Access Key ID
# Enter your AWS Secret Access Key
# Enter your region (e.g., us-east-1)
```

### Step 2: Setup Project

```bash
# Install dependencies
pip install -r requirements.txt

# Copy and edit environment file
cp .env.example .env
# Edit .env - remove or comment out DYNAMODB_ENDPOINT_URL
```

### Step 3: Create Table in AWS

```bash
python scripts/setup_table.py
```

### Step 4: Run Examples

```bash
python examples/basic_operations.py
```

## What's Next?

### Explore Examples

```bash
# Basic CRUD operations
python examples/basic_operations.py

# Advanced queries with GSI/LSI
python examples/advanced_queries.py

# Transaction examples
python examples/transactions.py

# Batch operations
python examples/batch_operations.py
```

### Read Documentation

- [`docs/TABLE_DESIGN.md`](docs/TABLE_DESIGN.md) - Understand the single table design
- [`docs/ACCESS_PATTERNS.md`](docs/ACCESS_PATTERNS.md) - Learn about query patterns
- [`docs/BEST_PRACTICES.md`](docs/BEST_PRACTICES.md) - DynamoDB best practices

### Run Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src --cov-report=html

# Open coverage report
open htmlcov/index.html
```

### Use the API

```python
from src.inventory_manager import InventoryManager

# Initialize
manager = InventoryManager()

# Create a product
product = manager.create_product(
    product_id="PROD-001",
    name="Gaming Laptop",
    category="Electronics",
    base_price=1499.99,
    variants=[
        {
            "sku": "PROD-001-RTX3060",
            "gpu": "RTX 3060",
            "price": 1499.99,
            "stock": 25
        }
    ]
)

# Query by category
electronics = manager.get_products_by_category("Electronics")

# Update stock
manager.update_stock(
    sku="PROD-001-RTX3060",
    product_id="PROD-001",
    quantity_change=-1
)

# Create an order
order = manager.create_order_transaction(
    order_id="ORD-001",
    customer_id="CUST-001",
    items=[
        {"sku": "PROD-001-RTX3060", "quantity": 1, "price": 1499.99}
    ]
)
```

## Common Tasks

### View Table Contents (Local)

```bash
# Install AWS CLI if not already installed
aws dynamodb scan \
    --table-name InventorySystem \
    --endpoint-url http://localhost:8000 \
    --region us-east-1
```

### Delete and Recreate Table

```bash
# Delete table
python scripts/setup_table.py delete

# Recreate table
python scripts/setup_table.py
```

### Stop Local DynamoDB

```bash
docker stop dynamodb-local
docker rm dynamodb-local
```

## Troubleshooting

### Connection Refused

**Problem**: `ConnectionRefusedError: [Errno 111] Connection refused`

**Solution**: Make sure DynamoDB Local is running:
```bash
docker ps | grep dynamodb-local
```

### Table Already Exists

**Problem**: `ResourceInUseException: Table already exists`

**Solution**: Either:
1. Delete the table first: `python scripts/setup_table.py delete`
2. Or just proceed - the error is harmless if you want to keep existing data

### Import Errors

**Problem**: `ModuleNotFoundError: No module named 'boto3'`

**Solution**: Install dependencies:
```bash
pip install -r requirements.txt
```

### AWS Credentials Not Found

**Problem**: `NoCredentialsError: Unable to locate credentials`

**Solution**: Configure AWS credentials:
```bash
aws configure
# OR
export AWS_ACCESS_KEY_ID=your_key
export AWS_SECRET_ACCESS_KEY=your_secret
```

## Learning Path

1. **Beginner**: Run `basic_operations.py` and understand CRUD operations
2. **Intermediate**: Study `TABLE_DESIGN.md` and understand single table design
3. **Advanced**: Implement custom queries using GSI/LSI patterns
4. **Expert**: Add new entity types and access patterns

## Key Concepts to Understand

- **Single Table Design**: Multiple entity types in one table
- **Partition Key (PK)**: Determines which partition stores the item
- **Sort Key (SK)**: Enables range queries within a partition
- **GSI**: Query by different attributes without scanning
- **LSI**: Alternative sort order for same partition
- **Transactions**: ACID guarantees for multiple items
- **Batch Operations**: Efficient bulk reads/writes

## Resources

- [AWS DynamoDB Documentation](https://docs.aws.amazon.com/dynamodb/)
- [DynamoDB Best Practices Guide](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/best-practices.html)
- [The DynamoDB Book](https://www.dynamodbbook.com/)
- [AWS re:Invent DynamoDB Videos](https://www.youtube.com/results?search_query=aws+reinvent+dynamodb)

## Need Help?

- Check the documentation in the `docs/` folder
- Look at example code in `examples/`
- Review test cases in `tests/`
- Open an issue on GitHub

---

Happy coding! 🚀
