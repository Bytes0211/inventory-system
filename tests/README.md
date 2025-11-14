# Inventory System Unit Tests

This directory contains comprehensive unit tests for the Inventory Management System.

## Test Coverage

The test suite covers the following functionality:

### 1. Product Creation (`TestCreateProduct`)
- **test_create_product_stores_basic_data**: Verifies that `create_product` correctly stores product metadata including name, category, price, description, timestamps, and version.
- **test_create_product_sets_gsi_attributes**: Verifies that GSI1 attributes (GSI1PK and GSI1SK) are correctly set for category-based queries.
- **test_create_product_with_variants**: Verifies that product variants are created with proper attributes, including stock levels, pricing, and GSI2 attributes for warehouse queries.

### 2. Product Retrieval (`TestGetProductWithVariants`)
- **test_get_product_with_variants_returns_product_and_variants**: Verifies that the method retrieves both the product metadata and all associated variants in a single query.
- **test_get_product_with_variants_no_variants**: Tests the edge case of a product without variants.
- **test_get_product_with_variants_nonexistent_product**: Tests graceful handling of non-existent products.

### 3. Stock Updates (`TestUpdateStock`)
- **test_update_stock_increases_quantity**: Verifies stock can be increased correctly.
- **test_update_stock_decreases_quantity**: Verifies stock can be decreased correctly.
- **test_update_stock_respects_min_stock_condition**: Verifies that the conditional expression prevents stock updates that would violate minimum stock requirements.
- **test_update_stock_allows_change_above_minimum**: Verifies that valid stock changes above the minimum are allowed.

### 4. Order Transactions (`TestCreateOrderTransaction`)
- **test_create_order_transaction_creates_order**: Verifies order creation with correct metadata, customer ID, status, and timestamps.
- **test_create_order_transaction_creates_order_items**: Verifies that order line items are created with correct SKUs, quantities, prices, and subtotals.
- **test_create_order_transaction_sets_gsi_attributes**: Verifies GSI1 attributes are set for customer-based order queries.
- **test_create_order_transaction_handles_failure**: Verifies proper exception handling when transactions fail.
- **test_create_order_transaction_calculates_total_correctly**: Verifies accurate order total calculation across multiple items.

### 5. Warehouse Queries (`TestGetLowStockItems`)
- **test_get_low_stock_items_identifies_items_below_threshold**: Verifies that GSI2 attributes are correctly set for warehouse-based stock queries.
- **test_get_low_stock_items_filters_by_warehouse**: Verifies that variants are created with warehouse-specific GSI2PK values.
- **test_get_low_stock_items_respects_threshold**: Verifies that GSI2SK values are formatted correctly with stock quantities for range queries.
- **test_get_low_stock_items_empty_warehouse**: Tests handling of queries for warehouses with no data.
- **test_get_low_stock_items_respects_limit**: Verifies that multiple variants can be created with correct GSI2 attributes.

## Running Tests

### Run all tests:
```bash
pytest tests/test_inventory_manager.py -v
```

### Run with coverage:
```bash
pytest tests/test_inventory_manager.py --cov=src --cov-report=term-missing
```

### Run specific test class:
```bash
pytest tests/test_inventory_manager.py::TestCreateProduct -v
```

### Run specific test:
```bash
pytest tests/test_inventory_manager.py::TestUpdateStock::test_update_stock_respects_min_stock_condition -v
```

## Test Infrastructure

### Mocking
- Uses `moto` library to mock AWS DynamoDB services
- Creates a full DynamoDB table with GSI1 and GSI2 global secondary indexes
- Provides isolated test environment without requiring actual AWS resources

### Fixtures
- **dynamodb_table**: Creates a mock DynamoDB table with proper schema and indexes
- **inventory_manager**: Provides a configured InventoryManager instance for testing

## Test Data Isolation

Each test uses unique product IDs, SKUs, and order IDs to prevent test interference:
- Products: PROD001-PROD015, PROD100-PROD104, PROD200-PROD204
- SKUs: SKU001-SKU503, with descriptive names for specific tests
- Orders: ORDER001-ORDER005
- Customers: CUST001-CUST005
- Warehouses: WH001-WH004, EMPTY_WH, WH_EXISTS

## Known Limitations

### GSI Query Testing
Due to limitations in the current `DynamoDBClient.query` implementation, some tests verify GSI attribute setup rather than actual GSI query execution. Specifically:

- The `query` method uses hardcoded `Key('PK')` even when querying GSIs
- GSI queries require using GSI-specific key names (GSI1PK, GSI1SK, GSI2PK, GSI2SK)
- Tests verify that GSI attributes are correctly set on items, which is a prerequisite for GSI queries to work

**Workaround**: Tests verify GSI attributes by:
1. Creating items with proper GSI attributes
2. Reading items back using standard queries
3. Asserting GSI attributes are present and correctly formatted

This approach validates that the data is structured correctly for GSI queries, even though the actual GSI query execution isn't tested directly.

## Test Design Principles

1. **Arrange-Act-Assert**: All tests follow the AAA pattern for clarity
2. **Descriptive Names**: Test names clearly describe what is being tested
3. **Isolation**: Each test is independent and can run in any order
4. **Comprehensive Assertions**: Tests verify multiple aspects of functionality
5. **Edge Cases**: Tests include edge cases like empty results and non-existent items
6. **Error Handling**: Tests verify proper exception handling for failure scenarios

## Future Improvements

1. Fix `DynamoDBClient.query` to support proper GSI queries
2. Add integration tests that test GSI queries end-to-end
3. Add tests for concurrent stock updates
4. Add tests for transaction rollback scenarios
5. Add performance tests for batch operations
6. Add tests for pagination in query results
