# DynamoDB Table Design

## Single Table Design Philosophy

This project uses **single table design**, a DynamoDB best practice where multiple entity types are stored in one table. This approach:

- Reduces the number of tables to manage
- Enables efficient queries across related entities
- Minimizes roundtrips to the database
- Reduces costs by consolidating capacity

## Table Schema

### Primary Keys

**Partition Key (PK)**: Identifies the entity type and ID
- Format: `{ENTITY_TYPE}#{ID}`
- Examples: `PRODUCT#LAPTOP-001`, `ORDER#ORD-12345`, `WAREHOUSE#WEST`

**Sort Key (SK)**: Provides hierarchical structure and enables range queries
- Format: `{METADATA|VARIANT#{id}|ITEM#{id}}`
- Examples: `METADATA`, `VARIANT#LAPTOP-001-16GB`, `ITEM#001`

### Entity Types

#### 1. Product (Metadata)
```
PK: PRODUCT#{product_id}
SK: METADATA
Attributes:
  - ProductId
  - Name
  - Category
  - BasePrice
  - Description
  - CreatedAt
  - UpdatedAt
  - Version
  - GSI1PK: CATEGORY#{category}
  - GSI1SK: PRICE#{price}#{product_id}
```

#### 2. Product Variant
```
PK: PRODUCT#{product_id}
SK: VARIANT#{sku}
Attributes:
  - ProductId
  - SKU
  - Price
  - Stock
  - Attributes (map)
  - CreatedAt
  - UpdatedAt
  - GSI2PK: STOCK#{warehouse}
  - GSI2SK: QTY#{stock}#{sku}
```

#### 3. Order (Metadata)
```
PK: ORDER#{order_id}
SK: METADATA
Attributes:
  - OrderId
  - CustomerId
  - Total
  - Status
  - CreatedAt
  - UpdatedAt
  - GSI1PK: CUSTOMER#{customer_id}
  - GSI1SK: ORDER#{timestamp}#{order_id}
```

#### 4. Order Item
```
PK: ORDER#{order_id}
SK: ITEM#{item_number}
Attributes:
  - SKU
  - Quantity
  - Price
  - Subtotal
```

## Global Secondary Indexes (GSI)

### GSI1: Category and Customer Queries

**Purpose**: Query products by category or orders by customer

**Keys**:
- GSI1PK (Partition Key)
  - `CATEGORY#{category}` for products
  - `CUSTOMER#{customer_id}` for orders
- GSI1SK (Sort Key)
  - `PRICE#{price}#{product_id}` for products (enables price-based sorting)
  - `ORDER#{timestamp}#{order_id}` for orders (chronological ordering)

**Use Cases**:
- List all products in a category
- Find products within a price range
- Get all orders for a customer
- Get customer's recent orders

**Example Queries**:
```python
# Get all electronics
GSI1PK = "CATEGORY#Electronics"

# Get affordable electronics (under $200)
GSI1PK = "CATEGORY#Electronics"
Filter: BasePrice <= 200

# Get customer's orders
GSI1PK = "CUSTOMER#CUST-12345"
GSI1SK begins_with "ORDER#"
```

### GSI2: Warehouse and Stock Queries

**Purpose**: Query inventory by warehouse and stock levels

**Keys**:
- GSI2PK (Partition Key): `STOCK#{warehouse}`
- GSI2SK (Sort Key): `QTY#{stock:010d}#{sku}` (zero-padded for sorting)

**Use Cases**:
- List inventory by warehouse
- Find low-stock items
- Get items sorted by quantity

**Example Queries**:
```python
# Get all items in WEST warehouse
GSI2PK = "STOCK#WEST"

# Get low stock items (< 10 units)
GSI2PK = "STOCK#WEST"
GSI2SK <= "QTY#0000000010#ZZZZZZ"
```

## Local Secondary Index (LSI)

### LSI1: Time-Based Queries

**Purpose**: Query items sorted by creation date within the same partition

**Keys**:
- PK (Partition Key): Same as main table
- CreatedAt (Sort Key): ISO timestamp

**Use Cases**:
- Get product variants sorted by creation date
- Get order items in chronological order

**Example Query**:
```python
# Get recently added variants for a product
PK = "PRODUCT#LAPTOP-001"
Sort by CreatedAt descending
```

## Access Patterns

### Supported Queries

1. **Get product by ID**
   - Operation: GetItem
   - Keys: PK=`PRODUCT#{id}`, SK=`METADATA`

2. **Get all variants of a product**
   - Operation: Query
   - Key: PK=`PRODUCT#{id}`
   - Condition: SK begins_with `VARIANT#`

3. **List products by category**
   - Operation: Query on GSI1
   - Keys: GSI1PK=`CATEGORY#{category}`

4. **Find products in price range**
   - Operation: Query on GSI1
   - Keys: GSI1PK=`CATEGORY#{category}`
   - Filter: BasePrice between min and max

5. **Get warehouse inventory**
   - Operation: Query on GSI2
   - Keys: GSI2PK=`STOCK#{warehouse}`

6. **Find low stock items**
   - Operation: Query on GSI2
   - Keys: GSI2PK=`STOCK#{warehouse}`, GSI2SK <= threshold

7. **Get customer orders**
   - Operation: Query on GSI1
   - Keys: GSI1PK=`CUSTOMER#{id}`, GSI1SK begins_with `ORDER#`

8. **Get order with items**
   - Operation: Query
   - Key: PK=`ORDER#{id}`

9. **Get recent variants (by creation date)**
   - Operation: Query on LSI1
   - Keys: PK=`PRODUCT#{id}`, sort by CreatedAt

## Key Design Patterns

### 1. Hierarchical Keys
Using `#` separator to create entity type prefixes enables:
- Clear entity identification
- Easy querying by entity type
- Prevention of key collisions

### 2. Composite Sort Keys
Combining multiple attributes in sort keys (e.g., `PRICE#{price}#{id}`) allows:
- Sorting by one attribute (price)
- Unique identification with secondary attribute (id)
- Efficient range queries

### 3. Sparse Indexes
Not all items have GSI attributes. This is intentional:
- Order items don't need GSI1/GSI2
- Reduces index storage costs
- Only relevant items appear in indexes

### 4. Overloaded GSI Keys
GSI1PK serves multiple purposes:
- `CATEGORY#{category}` for products
- `CUSTOMER#{customer_id}` for orders

This is efficient because these queries never overlap.

## Capacity Planning

### Write Capacity
- Each product creation: 1 WCU for product + 1 WCU per variant + 2 GSI WCUs
- Each order creation: 1 WCU for order + 1 WCU per item + 1 GSI WCU

### Read Capacity
- Get product: 1 RCU (strongly consistent) or 0.5 RCU (eventually consistent)
- Query variants: Depends on number of variants
- GSI queries: Consume RCUs from the index

### Optimization Tips
1. Use batch operations when possible (up to 25 items)
2. Use eventually consistent reads when possible (50% cost reduction)
3. Consider on-demand billing for unpredictable workloads
4. Use projection expressions to fetch only needed attributes
5. Implement caching for frequently accessed items

## Data Modeling Best Practices

### 1. Think in Access Patterns First
Before designing the schema, list all query patterns your application needs.

### 2. Denormalize When Beneficial
Store redundant data to avoid joins. Example: Store product name in order items.

### 3. Use Transactions for ACID Requirements
When creating orders that update stock, use transactions to ensure atomicity.

### 4. Implement Optimistic Locking
Use version numbers to prevent concurrent update conflicts.

### 5. Consider Item Size Limits
- Maximum item size: 400 KB
- Large items consume more capacity units
- Use S3 for large binary data, store references in DynamoDB

## Evolution and Migration

### Adding New Entity Types
To add new entities (e.g., SUPPLIER):
1. Define PK/SK format
2. Add GSI keys if needed
3. Update access patterns documentation
4. No table recreation needed!

### Schema Changes
- Adding attributes: Just start writing them (no migration needed)
- Removing attributes: Stop writing them, optionally clean up old data
- Changing keys: Requires data migration

### Data Migration Strategy
```python
# Example: Update all products with new attribute
products = scan_all_products()
for product in products:
    product['NewAttribute'] = calculate_value(product)
    batch_write([product])
```

## Monitoring and Optimization

### Key Metrics to Monitor
1. **Consumed Capacity**: Track WCU/RCU usage
2. **Throttled Requests**: Indicates capacity issues
3. **Hot Partitions**: Uneven data distribution
4. **Query vs Scan Ratio**: High scan ratio indicates design issues

### Performance Tuning
1. Use Query instead of Scan whenever possible
2. Implement pagination for large result sets
3. Use parallel scans only when necessary
4. Consider caching frequently accessed items
5. Batch operations for bulk reads/writes

---

## Further Reading

- [AWS DynamoDB Best Practices](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/best-practices.html)
- [Single Table Design with Rick Houlihan](https://www.youtube.com/watch?v=HaEPXoXVf2k)
- [The DynamoDB Book by Alex DeBrie](https://www.dynamodbbook.com/)
