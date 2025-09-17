"""Data loading service - wrapper around existing db_load functionality"""

import tempfile
import json
import os
import csv
import logging
from typing import List, Dict, Any, Union

# Import existing data loading functions
from data_loading.db_load import loadJsonToDB, delete_site

logger = logging.getLogger(__name__)


class DataLoadingService:
    """Service for loading data from payloads using existing db_load logic"""

    @staticmethod
    async def load_data_from_payload(
        site_name: str,
        content_type: str, 
        data: Union[List[Dict], str, Dict],
        **options
    ) -> int:
        """
        Load data from payload by creating temporary files and calling existing logic
        
        Args:
            site_name: Site identifier for grouping data
            content_type: Data format (jsonld, json, rss, csv)
            data: Actual data payload
            **options: Additional options for data loading
            
        Returns:
            Number of documents loaded
        """
        temp_file = None
        try:
            logger.info(f"Loading {content_type} data for site '{site_name}'")

            # Create temporary file based on content type
            if content_type == "jsonld":
                temp_file = await DataLoadingService._create_jsonld_temp_file(data)

            elif content_type == "json":
                temp_file = await DataLoadingService._create_json_temp_file(data)

            elif content_type == "rss":
                temp_file = await DataLoadingService._create_rss_temp_file(data)

            elif content_type == "csv":
                temp_file = await DataLoadingService._create_csv_temp_file(data)

            else:
                raise ValueError(f"Unsupported content_type: {content_type}")

            logger.info(f"Created temporary file: {temp_file}")

            # Call existing db_load function with temp file
            result = await loadJsonToDB(
                temp_file,
                site_name,
                options.get('batch_size', 100),
                options.get('delete_existing', False),
                options.get('force_recompute', False),
                options.get('database')
            )

            logger.info(f"Successfully loaded {result} documents for site '{site_name}'")
            return result

        except Exception as e:
            logger.error(f"Error loading data for site '{site_name}': {str(e)}")
            raise

        finally:
            # Clean up temp file
            if temp_file and os.path.exists(temp_file):
                try:
                    os.unlink(temp_file)
                    logger.debug(f"Cleaned up temporary file: {temp_file}")
                except Exception as e:
                    logger.warning(f"Failed to clean up temp file {temp_file}: {e}")

    @staticmethod
    async def delete_site_data(site_name: str, database: str = None) -> int:
        """
        Delete all data for a site
        
        Args:
            site_name: Site identifier
            database: Specific database to use
            
        Returns:
            Number of documents deleted
        """
        logger.info(f"Deleting all data for site '{site_name}'")

        try:
            result = await delete_site(site_name, database)
            logger.info(f"Successfully deleted {result} documents for site '{site_name}'")
            return result
        except Exception as e:
            logger.error(f"Error deleting site '{site_name}': {str(e)}")
            raise

    @staticmethod
    async def _create_jsonld_temp_file(data: List[Dict]) -> str:
        """Create temp file with line-delimited JSON-LD objects"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.jsonld', delete=False, encoding='utf-8') as f:
            for item in data:
                # First check for standard JSON-LD fields at root level
                has_identifier = any(field in item for field in ['@id', 'url', 'identifier'])
                has_name = 'name' in item
                
                # If standard fields are missing, extract from beckn structure
                if not has_identifier or not has_name:
                    extracted_info = DataLoadingService._extract_beckn_identifiers(item)
                    
                    # Add @id if missing
                    if not has_identifier:
                        if extracted_info['id']:
                            item['@id'] = extracted_info['id']
                        elif extracted_info['name']:
                            item['@id'] = f"beckn:{extracted_info['name'].replace(' ', '-').lower()}"
                        else:
                            # Fallback to synthetic ID
                            item_id = (item.get('id') or 
                                      item.get('beckn:id') or 
                                      item.get('name') or 
                                      str(hash(str(item))))
                            item['@id'] = f"synthetic:{item_id}"
                    
                    # Add url if missing and extracted
                    if 'url' not in item and extracted_info['url']:
                        item['url'] = extracted_info['url']
                    
                    # Add name if missing and extracted
                    if 'name' not in item and extracted_info['name']:
                        item['name'] = extracted_info['name']
                
                # Each JSON-LD object on its own line (JSONL format)
                json_line = json.dumps(item, separators=(',', ':'), ensure_ascii=False)
                f.write(json_line + '\n')
            return f.name

    @staticmethod
    def _extract_beckn_identifiers(item: Dict) -> Dict[str, str]:
        """
        Extract url, name, and id from nested beckn structure
        
        Args:
            item: The top-level item containing catalogs
            
        Returns:
            Dict with extracted 'id', 'name', 'url' (None if not found)
        """
        result = {'id': None, 'name': None, 'url': None}
        
        try:
            # Navigate through beckn structure: catalogs -> beckn:items
            catalogs = item.get('catalogs', [])
            if not catalogs:
                return result
                
            for catalog in catalogs:
                beckn_items = catalog.get('beckn:items', [])
                if not beckn_items:
                    continue
                    
                # Take the first item (could be enhanced to handle multiple items)
                beckn_item = beckn_items[0]
                
                # Extract beckn:id
                beckn_id = beckn_item.get('beckn:id')
                if beckn_id:
                    result['id'] = beckn_id
                
                # Extract name from beckn:descriptor
                descriptor = beckn_item.get('beckn:descriptor', {})
                schema_name = descriptor.get('schema:name')
                if schema_name:
                    result['name'] = schema_name
                
                # Extract url if present (rare in beckn, but check)
                url = beckn_item.get('url') or beckn_item.get('@id')
                if url:
                    result['url'] = url
                
                # If we found something, return it (prioritize first item)
                if any(result.values()):
                    break
                    
        except (KeyError, TypeError, IndexError) as e:
            logger.debug(f"Error extracting beckn identifiers: {e}")
            
        return result

    @staticmethod
    async def _create_json_temp_file(data: List[Dict]) -> str:
        """Create temp file with line-delimited JSON objects"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False, encoding='utf-8') as f:
            for item in data:
                # Add URL if missing (required by existing logic)
                if 'url' not in item:
                    # Generate synthetic URL based on available fields
                    item_id = item.get('id') or item.get('name') or str(hash(str(item)))
                    item['url'] = f"synthetic:{item_id}"

                json_line = json.dumps(item, ensure_ascii=False).replace('\n', ' ')
                f.write(json_line + '\n')
            return f.name

    @staticmethod
    async def _create_rss_temp_file(data: str) -> str:
        """Create temp file with RSS XML content"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.xml', delete=False, encoding='utf-8') as f:
            f.write(data)
            return f.name

    @staticmethod
    async def _create_csv_temp_file(data: List[Dict]) -> str:
        """Create temp CSV file from array of objects"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8', newline='') as f:
            if data:
                # Get all possible fieldnames from all records
                fieldnames = set()
                for item in data:
                    fieldnames.update(item.keys())
                fieldnames = sorted(list(fieldnames))

                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(data)
            return f.name
