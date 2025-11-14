"""
Setup script to create the DynamoDB table with GSI and LSI.
Run this script to initialize the inventory system table.
"""
import os
import boto3
from botocore.exceptions import ClientError


def create_table():
    """Create the InventorySystem table with indexes."""
    
    table_name = os.getenv('DYNAMODB_TABLE_NAME', 'InventorySystem')
    endpoint_url = os.getenv('DYNAMODB_ENDPOINT_URL')
    region = os.getenv('AWS_REGION', 'us-east-1')
    
    # Create DynamoDB client
    if endpoint_url:
        dynamodb = boto3.client(
            'dynamodb',
            endpoint_url=endpoint_url,
            region_name=region
        )
    else:
        dynamodb = boto3.client('dynamodb', region_name=region)
    
    # Table definition
    table_params = {
        'TableName': table_name,
        'KeySchema': [
            {'AttributeName': 'PK', 'KeyType': 'HASH'},   # Partition key
            {'AttributeName': 'SK', 'KeyType': 'RANGE'}   # Sort key
        ],
        'AttributeDefinitions': [
            {'AttributeName': 'PK', 'AttributeType': 'S'},
            {'AttributeName': 'SK', 'AttributeType': 'S'},
            {'AttributeName': 'GSI1PK', 'AttributeType': 'S'},
            {'AttributeName': 'GSI1SK', 'AttributeType': 'S'},
            {'AttributeName': 'GSI2PK', 'AttributeType': 'S'},
            {'AttributeName': 'GSI2SK', 'AttributeType': 'S'},
            {'AttributeName': 'CreatedAt', 'AttributeType': 'S'}
        ],
        'GlobalSecondaryIndexes': [
            {
                'IndexName': 'GSI1',
                'KeySchema': [
                    {'AttributeName': 'GSI1PK', 'KeyType': 'HASH'},
                    {'AttributeName': 'GSI1SK', 'KeyType': 'RANGE'}
                ],
                'Projection': {'ProjectionType': 'ALL'},
                'ProvisionedThroughput': {
                    'ReadCapacityUnits': 5,
                    'WriteCapacityUnits': 5
                }
            },
            {
                'IndexName': 'GSI2',
                'KeySchema': [
                    {'AttributeName': 'GSI2PK', 'KeyType': 'HASH'},
                    {'AttributeName': 'GSI2SK', 'KeyType': 'RANGE'}
                ],
                'Projection': {'ProjectionType': 'ALL'},
                'ProvisionedThroughput': {
                    'ReadCapacityUnits': 5,
                    'WriteCapacityUnits': 5
                }
            }
        ],
        'LocalSecondaryIndexes': [
            {
                'IndexName': 'LSI1',
                'KeySchema': [
                    {'AttributeName': 'PK', 'KeyType': 'HASH'},
                    {'AttributeName': 'CreatedAt', 'KeyType': 'RANGE'}
                ],
                'Projection': {'ProjectionType': 'ALL'}
            }
        ],
        'BillingMode': 'PROVISIONED',
        'ProvisionedThroughput': {
            'ReadCapacityUnits': 5,
            'WriteCapacityUnits': 5
        },
        'StreamSpecification': {
            'StreamEnabled': True,
            'StreamViewType': 'NEW_AND_OLD_IMAGES'
        }
    }
    
    try:
        response = dynamodb.create_table(**table_params)
        print(f"✓ Creating table '{table_name}'...")
        print(f"✓ Table ARN: {response['TableDescription']['TableArn']}")
        
        # Wait for table to be active
        print("Waiting for table to become active...")
        waiter = dynamodb.get_waiter('table_exists')
        waiter.wait(TableName=table_name)
        
        print(f"✓ Table '{table_name}' is now active!")
        print("\nTable details:")
        print(f"  - Partition Key: PK (String)")
        print(f"  - Sort Key: SK (String)")
        print(f"  - GSI1: GSI1PK, GSI1SK (for category/customer queries)")
        print(f"  - GSI2: GSI2PK, GSI2SK (for warehouse/stock queries)")
        print(f"  - LSI1: PK, CreatedAt (for time-based queries)")
        print(f"  - Stream: Enabled (NEW_AND_OLD_IMAGES)")
        
        return response
        
    except ClientError as e:
        if e.response['Error']['Code'] == 'ResourceInUseException':
            print(f"⚠ Table '{table_name}' already exists")
        else:
            print(f"✗ Error creating table: {e.response['Error']['Message']}")
            raise


def delete_table():
    """Delete the InventorySystem table."""
    
    table_name = os.getenv('DYNAMODB_TABLE_NAME', 'InventorySystem')
    endpoint_url = os.getenv('DYNAMODB_ENDPOINT_URL')
    region = os.getenv('AWS_REGION', 'us-east-1')
    
    if endpoint_url:
        dynamodb = boto3.client(
            'dynamodb',
            endpoint_url=endpoint_url,
            region_name=region
        )
    else:
        dynamodb = boto3.client('dynamodb', region_name=region)
    
    try:
        dynamodb.delete_table(TableName=table_name)
        print(f"✓ Deleting table '{table_name}'...")
        
        # Wait for table to be deleted
        waiter = dynamodb.get_waiter('table_not_exists')
        waiter.wait(TableName=table_name)
        
        print(f"✓ Table '{table_name}' has been deleted")
        
    except ClientError as e:
        if e.response['Error']['Code'] == 'ResourceNotFoundException':
            print(f"⚠ Table '{table_name}' does not exist")
        else:
            print(f"✗ Error deleting table: {e.response['Error']['Message']}")
            raise


if __name__ == '__main__':
    import sys
    
    # Load environment variables from .env file if it exists
    try:
        from dotenv import load_dotenv
        load_dotenv()
    except ImportError:
        pass
    
    if len(sys.argv) > 1 and sys.argv[1] == 'delete':
        delete_table()
    else:
        create_table()
