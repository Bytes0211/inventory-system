"""
DynamoDB client wrapper providing a unified interface for DynamoDB operations.
Supports both AWS DynamoDB and local DynamoDB endpoints.
"""
import os
import boto3
from boto3.dynamodb.conditions import Key, Attr
from botocore.exceptions import ClientError
from typing import Dict, List, Any, Optional


class DynamoDBClient:
    """Wrapper class for DynamoDB operations with error handling."""
    
    def __init__(self, table_name: str = None, endpoint_url: str = None):
        """
        Initialize DynamoDB client.
        
        Args:
            table_name: Name of the DynamoDB table
            endpoint_url: Optional endpoint URL for local DynamoDB
        """
        self.table_name = table_name or os.getenv('DYNAMODB_TABLE_NAME', 'InventorySystem')
        endpoint = endpoint_url or os.getenv('DYNAMODB_ENDPOINT_URL')
        region = os.getenv('AWS_REGION', 'us-east-1')
        
        # Create DynamoDB resource
        if endpoint:
            self.dynamodb = boto3.resource(
                'dynamodb',
                endpoint_url=endpoint,
                region_name=region
            )
        else:
            self.dynamodb = boto3.resource('dynamodb', region_name=region)
        
        self.table = self.dynamodb.Table(self.table_name)
        self.client = boto3.client(
            'dynamodb',
            endpoint_url=endpoint,
            region_name=region
        )
    
    def put_item(self, item: Dict[str, Any]) -> Dict[str, Any]:
        """
        Put an item into the table.
        
        Args:
            item: Dictionary representing the item to put
            
        Returns:
            Response from DynamoDB
        """
        try:
            response = self.table.put_item(Item=item)
            return response
        except ClientError as e:
            print(f"Error putting item: {e.response['Error']['Message']}")
            raise
    
    def get_item(self, pk: str, sk: str) -> Optional[Dict[str, Any]]:
        """
        Get an item by primary key.
        
        Args:
            pk: Partition key value
            sk: Sort key value
            
        Returns:
            Item if found, None otherwise
        """
        try:
            response = self.table.get_item(
                Key={'PK': pk, 'SK': sk}
            )
            return response.get('Item')
        except ClientError as e:
            print(f"Error getting item: {e.response['Error']['Message']}")
            raise
    
    def query(self, 
              pk: str,
              sk_condition: Optional[Any] = None,
              filter_expression: Optional[Any] = None,
              index_name: Optional[str] = None,
              limit: Optional[int] = None,
              scan_forward: bool = True) -> List[Dict[str, Any]]:
        """
        Query items with a partition key.
        
        Args:
            pk: Partition key value
            sk_condition: Optional sort key condition
            filter_expression: Optional filter expression
            index_name: Optional GSI/LSI name
            limit: Maximum number of items to return
            scan_forward: Sort order (True for ascending)
            
        Returns:
            List of items
        """
        try:
            key_condition = Key('PK').eq(pk)
            if sk_condition:
                key_condition = key_condition & sk_condition
            
            query_params = {
                'KeyConditionExpression': key_condition,
                'ScanIndexForward': scan_forward
            }
            
            if filter_expression:
                query_params['FilterExpression'] = filter_expression
            
            if index_name:
                query_params['IndexName'] = index_name
            
            if limit:
                query_params['Limit'] = limit
            
            response = self.table.query(**query_params)
            items = response.get('Items', [])
            
            # Handle pagination
            while 'LastEvaluatedKey' in response:
                query_params['ExclusiveStartKey'] = response['LastEvaluatedKey']
                response = self.table.query(**query_params)
                items.extend(response.get('Items', []))
            
            return items
        except ClientError as e:
            print(f"Error querying items: {e.response['Error']['Message']}")
            raise
    
    def update_item(self,
                    pk: str,
                    sk: str,
                    update_expression: str,
                    expression_values: Dict[str, Any],
                    condition_expression: Optional[str] = None) -> Dict[str, Any]:
        """
        Update an item with conditional expression.
        
        Args:
            pk: Partition key value
            sk: Sort key value
            update_expression: Update expression
            expression_values: Expression attribute values
            condition_expression: Optional condition expression
            
        Returns:
            Updated item attributes
        """
        try:
            update_params = {
                'Key': {'PK': pk, 'SK': sk},
                'UpdateExpression': update_expression,
                'ExpressionAttributeValues': expression_values,
                'ReturnValues': 'ALL_NEW'
            }
            
            if condition_expression:
                update_params['ConditionExpression'] = condition_expression
            
            response = self.table.update_item(**update_params)
            return response.get('Attributes', {})
        except ClientError as e:
            if e.response['Error']['Code'] == 'ConditionalCheckFailedException':
                print("Condition check failed - item may not exist or condition not met")
            else:
                print(f"Error updating item: {e.response['Error']['Message']}")
            raise
    
    def delete_item(self, pk: str, sk: str) -> Dict[str, Any]:
        """
        Delete an item.
        
        Args:
            pk: Partition key value
            sk: Sort key value
            
        Returns:
            Response from DynamoDB
        """
        try:
            response = self.table.delete_item(
                Key={'PK': pk, 'SK': sk}
            )
            return response
        except ClientError as e:
            print(f"Error deleting item: {e.response['Error']['Message']}")
            raise
    
    def batch_write(self, items: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Batch write items (up to 25 items).
        
        Args:
            items: List of items to write
            
        Returns:
            Response from DynamoDB
        """
        try:
            with self.table.batch_writer() as batch:
                for item in items:
                    batch.put_item(Item=item)
            return {'success': True, 'count': len(items)}
        except ClientError as e:
            print(f"Error in batch write: {e.response['Error']['Message']}")
            raise
    
    def batch_get(self, keys: List[Dict[str, str]]) -> List[Dict[str, Any]]:
        """
        Batch get items (up to 100 items).
        
        Args:
            keys: List of key dictionaries with 'pk' and 'sk'
            
        Returns:
            List of items
        """
        try:
            # Convert keys to DynamoDB format
            dynamodb_keys = [
                {'PK': key['pk'], 'SK': key['sk']} 
                for key in keys
            ]
            
            response = self.dynamodb.batch_get_item(
                RequestItems={
                    self.table_name: {
                        'Keys': dynamodb_keys
                    }
                }
            )
            
            return response.get('Responses', {}).get(self.table_name, [])
        except ClientError as e:
            print(f"Error in batch get: {e.response['Error']['Message']}")
            raise
    
    def transact_write(self, transact_items: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Execute a transaction with up to 25 items.
        
        Args:
            transact_items: List of transaction items (Put, Update, Delete, ConditionCheck)
            
        Returns:
            Response from DynamoDB
        """
        try:
            response = self.client.transact_write_items(
                TransactItems=transact_items
            )
            return response
        except ClientError as e:
            if e.response['Error']['Code'] == 'TransactionCanceledException':
                print("Transaction cancelled - check conditions")
            else:
                print(f"Error in transaction: {e.response['Error']['Message']}")
            raise
    
    def scan(self,
             filter_expression: Optional[Any] = None,
             limit: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        Scan the table (use sparingly - prefer Query when possible).
        
        Args:
            filter_expression: Optional filter expression
            limit: Maximum number of items to return
            
        Returns:
            List of items
        """
        try:
            scan_params = {}
            
            if filter_expression:
                scan_params['FilterExpression'] = filter_expression
            
            if limit:
                scan_params['Limit'] = limit
            
            response = self.table.scan(**scan_params)
            items = response.get('Items', [])
            
            # Handle pagination
            while 'LastEvaluatedKey' in response and (not limit or len(items) < limit):
                scan_params['ExclusiveStartKey'] = response['LastEvaluatedKey']
                response = self.table.scan(**scan_params)
                items.extend(response.get('Items', []))
            
            return items
        except ClientError as e:
            print(f"Error scanning table: {e.response['Error']['Message']}")
            raise
